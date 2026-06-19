# Keystone Photonics printable symbol

This folder contains a printable STL concept inspired by Keystone Photonics as
part of FormFactor.

## Research basis

Keystone Photonics is associated with additive-manufactured micro-optics,
lensed fiber probes, optical coupling, and wafer-level testing for silicon
photonics and co-packaged optics. FormFactor acquired Keystone Photonics to
strengthen silicon photonics / CPO wafer-test capabilities.

## Model concept

`keystone_photonics_printable_symbol.stl` is a symbolic desktop statuette:

- monolithic futuristic keystone-shaped body;
- raised photonic-core medallion;
- thick raised waveguide/circuit ribs;
- raised front text: `KEYSTONE PHOTONICS`;
- sturdy 120 mm x 59.4 mm x 75 mm body envelope.

The lettering is block/pixel geometry rather than an official logo trace. This
keeps the text robust at small scale and avoids making a fragile decorative
surface.

## Print notes

- Units: millimeters.
- Recommended technologies: SLS/MJF/resin/FDM.
- Recommended minimum nozzle/layer setup for FDM: 0.4 mm nozzle, 0.16-0.24 mm
  layers, supports enabled for the front medallion if your slicer asks for them.
- The model is built from overlapping closed solids; common slicers merge these
  shells during slicing.

## Regenerate

Run:

```bash
python3 generated/keystone-photonics-3d/generate_model.py
```
