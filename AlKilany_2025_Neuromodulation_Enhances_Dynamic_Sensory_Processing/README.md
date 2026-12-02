# AlKilany & Goodman (2025): dynamic sensory processing in SNNs

This is the separately located source package for the 2025 bioRxiv preprint [“Neuromodulation enhances dynamic sensory processing in spiking neural network models”](https://doi.org/10.1101/2025.07.25.666748). The original repository is [abdalalkilani/NeuromodulationSNN](https://github.com/abdalalkilani/NeuromodulationSNN). Source and tutorial are kept together under `src/` and `notebooks/`.

This package is a generic trained SNN with modelled neuromodulator variants. It is not AIM, a human auditory-periphery model, an answer/RT model or an LC–NE/ACh circuit. Import, external-CWD CLI help and an additive gain-zero identity check passed after relocation. Paper-result reproduction and connection to a human sensory baseline have not been run here. See [`module.json`](module.json) for provenance and status.

The package metadata uses `src/neuromod_snn`; install it from this directory with `pip install -e .` in an environment that has the listed PyTorch, NumPy and HDF5 dependencies.
