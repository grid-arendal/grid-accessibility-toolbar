# GRID-Arendal WordPress plugins

Three independently installed WordPress plugins share this development repository.

| Project | Migration releases |
| --- | --- |
| [GRID Accessibility Widget](grid-accessibility-toolbar/) | [Widget releases](https://github.com/grid-arendal/wordpress/releases/tag/v3.2.1) |
| [GRID Editorial Tools](grid-editorial-tools/) | [Editorial Tools releases](https://github.com/grid-arendal/wordpress/releases/tag/editorial-v1.0.2) |
| [GRID Cookie Consent](grid-cookie-consent/) | [Cookie Consent releases](https://github.com/grid-arendal/wordpress/releases/tag/consent-v1.0.6) |

Each directory has its own WordPress entry point, version, and package. Install the plugin ZIP for the project you need through **Plugins → Add New → Upload Plugin**. See the [installation guide](docs/INSTALLATION.md), [Cookie Consent integration guide](grid-cookie-consent/INTEGRATION.md), and [migration plan](INTEGRATION-PLAN.md) for combined 2.x installations.

GitHub Actions tests and packages the plugins separately. See [WordPress updates](docs/UPDATES.md) for publishing and the transition from the original repository.
