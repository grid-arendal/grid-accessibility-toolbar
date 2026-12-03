# 1.0.6

WordPress checks for new versions through the GRID-Arendal WordPress repository. Existing plugin settings and the installation directory are preserved.

Fix locally hosted GTranslate loaders starting before their consent-held settings. Gate the local loader and settings together so translation initialises after functional consent. Preserve denial, withdrawal, GPC, provider metadata and existing consent records. Adds PHP and browser regression coverage.
