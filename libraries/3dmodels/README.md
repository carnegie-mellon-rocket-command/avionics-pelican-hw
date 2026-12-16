# Project-local 3D models

EasyEDA/JLCEDA models use local project paths for portable KiCad viewing. Existing RV1106G3, EA3036C, W25N01GVZEIG and optional SC-20S models were restored to their PCB footprints.

- HX1188NLT, LCSC C9363, EasyEDA model `bf99164b09f34a2889cdd1e58af01d8f`.
- TYPE-C-31-M-12, LCSC C165948, EasyEDA model `617b05f9bba7410b96c001093d8189e4`.

USB801 model is rotated 180° and offset -1.35mm on local Y to align supplier model with the footprint; verify the connector seating and dimensions against the drawing. Supplier models are visual representations. Check model orientation, connector seating and 3D clearances against drawings and the enclosure before mechanical signoff. LAN9500A retains an approximate QFN model, not the exact exposed-pad model. Mounting holes and bare test pads do not need models.
