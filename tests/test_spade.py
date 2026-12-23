"""Tests for spade module (Hermite-Gaussian mode decomposition)."""
import math

import pytest
import numpy as np
from shunollo_core.perception.spade import (
    SPADEAnalyzer,
    create_spade_analyzer,
    MAX_SAFE_MODE,
    INTEGRATION_BOUNDS,
)


class TestSPADEAnalyzerInit:
    """Test SPADEAnalyzer initialization."""
    
    def test_default_initialization(self):
        analyzer = SPADEAnalyzer()
        assert analyzer.max_modes == 6
    
    def test_custom_max_modes(self):
        analyzer = SPADEAnalyzer(max_modes=10)
        assert analyzer.max_modes == 10
    
    def test_invalid_max_modes_raises(self):
        with pytest.raises(ValueError, match="max_modes must be positive"):
            SPADEAnalyzer(max_modes=0)
        
        with pytest.raises(ValueError, match="max_modes must be positive"):
            SPADEAnalyzer(max_modes=-5)
    
    def test_high_max_modes_warns(self):
        with pytest.warns(UserWarning, match="may cause numerical issues"):
            SPADEAnalyzer(max_modes=25)
    
    def test_repr(self):
        analyzer = SPADEAnalyzer(max_modes=8)
        repr_str = repr(analyzer)
        assert "SPADEAnalyzer" in repr_str
        assert "max_modes=8" in repr_str
    
    def test_factory_function(self):
        analyzer = create_spade_analyzer(max_modes=4)
        assert isinstance(analyzer, SPADEAnalyzer)
        assert analyzer.max_modes == 4


class TestHermiteGaussianMode:
    """Test Hermite-Gaussian mode generation."""
    
    def test_mode_shape(self):
        analyzer = SPADEAnalyzer()
        t = np.linspace(-4, 4, 100)
        mode = analyzer.hermite_gaussian_mode(0, t)
        
        assert mode.shape == (100,)
    
    def test_mode_normalization(self):
        analyzer = SPADEAnalyzer()
        # At ±8 the tails of the first six modes are negligible.
        t = np.linspace(-8, 8, 4097)
        modes = np.array([
            analyzer.hermite_gaussian_mode(n, t) for n in range(analyzer.max_modes)
        ])
        gram = (modes @ modes.T) * (t[1] - t[0])
        np.testing.assert_allclose(gram, np.eye(6), atol=1e-12, rtol=0)

    def test_finite_interval_retains_tail_loss(self):
        analyzer = SPADEAnalyzer(max_modes=1)
        result = analyzer.verify_orthonormality(n_samples=4097)
        # Integral of exp(-t²)/sqrt(pi) outside [-4, 4].
        assert result["max_diagonal_error"] == pytest.approx(math.erfc(4), abs=1e-12)
        assert not SPADEAnalyzer(max_modes=10).verify_orthonormality()["orthonormal"]
    
    def test_mode_out_of_range_raises(self):
        analyzer = SPADEAnalyzer(max_modes=5)
        t = np.linspace(-4, 4, 100)
        
        with pytest.raises(ValueError, match="Mode 5 >= max_modes 5"):
            analyzer.hermite_gaussian_mode(5, t)
    
    def test_mode_0_is_gaussian(self):
        analyzer = SPADEAnalyzer()
        t = np.linspace(-4, 4, 100)
        mode0 = analyzer.hermite_gaussian_mode(0, t)
        
        assert mode0[50] > mode0[0]
        assert mode0[50] > mode0[-1]


class TestVerifyOrthonormality:
    """Test orthonormality verification."""
    
    def test_low_modes_are_orthonormal(self):
        analyzer = SPADEAnalyzer(max_modes=4)
        result = analyzer.verify_orthonormality(n_samples=4000)
        
        assert result["max_off_diagonal"] < 1e-5
        assert result["max_diagonal_error"] < 1e-4
        assert result["orthonormal"]


class TestProjectToModes:
    """Test mode projection."""
    
    def test_output_shape(self):
        analyzer = SPADEAnalyzer(max_modes=6)
        signal = np.sin(np.linspace(0, 2 * np.pi, 256))
        coeffs = analyzer.project_to_modes(signal)
        
        assert coeffs.shape == (6,)
    
    def test_empty_signal(self):
        analyzer = SPADEAnalyzer()
        coeffs = analyzer.project_to_modes(np.array([]))
        
        assert np.all(coeffs == 0)
    
    def test_preserve_amplitude(self):
        analyzer = SPADEAnalyzer()
        signal = np.ones(100) * 5.0
        
        coeffs_norm = analyzer.project_to_modes(signal, preserve_amplitude=False)
        coeffs_amp = analyzer.project_to_modes(signal, preserve_amplitude=True)
        
        assert np.abs(coeffs_amp[0]) > np.abs(coeffs_norm[0])
    
    def test_gaussian_signal_mainly_mode_0(self):
        analyzer = SPADEAnalyzer(max_modes=6)
        t = np.linspace(-4, 4, 256)
        signal = np.exp(-t ** 2 / 2)
        
        coeffs = analyzer.project_to_modes(signal)
        
        assert np.abs(coeffs[0]) > np.abs(coeffs[1])
        assert np.abs(coeffs[0]) > np.abs(coeffs[2])


class TestDetectShadowSignal:
    """Test shadow signal detection."""
    
    def test_no_shadow_in_symmetric_signal(self):
        analyzer = SPADEAnalyzer()
        t = np.linspace(-4, 4, 256)
        signal = np.exp(-t ** 2 / 2)
        
        detected, delta, confidence = analyzer.detect_shadow_signal(signal)
        
        assert isinstance(detected, (bool, np.bool_))
        assert isinstance(delta, float)
        assert 0 <= confidence <= 1
    
    def test_empty_signal(self):
        analyzer = SPADEAnalyzer()
        detected, delta, confidence = analyzer.detect_shadow_signal(np.array([0, 0, 0]))
        
        assert not detected
        assert delta == 0.0
        assert confidence == 0.0


class TestReconstructFromModes:
    """Test signal reconstruction."""
    
    def test_reconstruction_shape(self):
        analyzer = SPADEAnalyzer()
        coeffs = np.array([1.0, 0.5, 0.2, 0.1, 0.05, 0.02])
        reconstructed = analyzer.reconstruct_from_modes(coeffs, n_samples=100)
        
        assert reconstructed.shape == (100,)
    
    def test_roundtrip_accuracy(self):
        analyzer = SPADEAnalyzer(max_modes=6)
        t = np.linspace(-4, 4, 256)
        original = np.exp(-t ** 2 / 2)
        
        coeffs = analyzer.project_to_modes(original, preserve_amplitude=True)
        reconstructed = analyzer.reconstruct_from_modes(coeffs, n_samples=256)
        
        relative_error = np.linalg.norm(original - reconstructed) / np.linalg.norm(original)
        assert relative_error < 1e-4


class TestAnalyzeModeSpectrum:
    """Test mode spectrum analysis."""

    @pytest.mark.parametrize("weight", [0.02, -0.25])
    def test_two_mode_scale_and_ratio(self, weight):
        # Closed forms independent of the implementation's polynomial evaluator.
        t = np.linspace(-4, 4, 4097)
        g = math.pi ** (-0.25) * np.exp(-t**2 / 2)
        h = math.sqrt(2) * t * g
        signal = g + weight * h
        analyzer = SPADEAnalyzer(max_modes=2)
        spectrum = analyzer.analyze_mode_spectrum(signal)

        # Cross term vanishes by parity. Integrate h² by parts on [-4, 4].
        c0 = math.erf(4)
        c1 = weight * (c0 - 8 * math.exp(-16) / math.sqrt(math.pi))
        expected = np.array([c0, c1])
        np.testing.assert_allclose(spectrum["coefficients"], expected, atol=1e-10, rtol=0)
        np.testing.assert_allclose(
            analyzer.project_to_modes(signal),
            expected / (np.linalg.norm(signal) + 1e-10),
            atol=1e-10, rtol=0,
        )
        assert spectrum["total_energy"] == pytest.approx(c0**2 + c1**2, abs=1e-10)
        ratio = abs(c1 / c0)
        assert spectrum["c1_c0_ratio"] == pytest.approx(ratio, abs=1e-10)
        detected, offset, confidence = analyzer.detect_shadow_signal(signal)
        assert detected == (ratio > 0.05)
        assert offset == pytest.approx(ratio / np.linalg.norm(signal))
        assert confidence == pytest.approx(min(1, ratio / 0.05))
        reconstructed = analyzer.reconstruct_from_modes(expected, len(t))
        np.testing.assert_allclose(reconstructed, c0 * g + c1 * h, atol=1e-12, rtol=0)
    
    def test_output_structure(self):
        analyzer = SPADEAnalyzer()
        signal = np.sin(np.linspace(0, 4 * np.pi, 256))
        result = analyzer.analyze_mode_spectrum(signal)
        
        assert "coefficients" in result
        assert "energies" in result
        assert "energy_fractions" in result
        assert "dominant_mode" in result
        assert "c1_c0_ratio" in result
        assert "orthogonality_warning" in result
        assert "total_energy" in result
    
    def test_energy_fractions_sum_to_one(self):
        analyzer = SPADEAnalyzer()
        signal = np.sin(np.linspace(0, 4 * np.pi, 256))
        result = analyzer.analyze_mode_spectrum(signal)
        
        fractions_sum = sum(result["energy_fractions"])
        assert fractions_sum == pytest.approx(1.0, rel=0.01)


class TestEstimateSeparationFeasibility:
    """Test separation feasibility estimation."""
    
    def test_output_structure(self):
        analyzer = SPADEAnalyzer()
        signal = np.sin(np.linspace(0, 4 * np.pi, 256))
        result = analyzer.estimate_separation_feasibility(signal)
        
        assert "feasibility" in result
        assert result["feasibility"] in ["HIGH", "MEDIUM", "LOW"]
        assert "mode_entropy" in result
        assert "warning" in result
        assert "spectrum" in result
