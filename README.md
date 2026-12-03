# GRID-Arendal WordPress plugins

Three independently installed WordPress plugins share this development repository.

| Project | Published downloads |
| --- | --- |
| [GRID Accessibility Widget](grid-accessibility-toolbar/) | [Widget releases](https://github.com/grid-arendal/grid-accessibility-toolbar/releases/tag/v3.2.0) |
| [GRID Editorial Tools](grid-editorial-tools/) | [Editorial Tools releases](https://github.com/grid-arendal/grid-accessibility-toolbar/releases/tag/editorial-v1.0.1) |
| [GRID Cookie Consent](grid-cookie-consent/) | [Cookie Consent releases](https://github.com/grid-arendal/grid-accessibility-toolbar/releases/tag/consent-v1.0.5) |

Each directory has its own WordPress entry point, version, and package. Install the plugin ZIP for the project you need through **Plugins → Add New → Upload Plugin**. See the [installation guide](docs/INSTALLATION.md), [Cookie Consent integration guide](grid-cookie-consent/INTEGRATION.md), and [migration plan](INTEGRATION-PLAN.md) for combined 2.x installations.

GitHub Actions checks the projects and builds separate ZIPs. These builds are for validation. The original [distribution repository](https://github.com/grid-arendal/grid-accessibility-toolbar/releases) hosts the production releases and update feeds that installed sites use. See [distribution and updates](docs/UPDATES.md).
