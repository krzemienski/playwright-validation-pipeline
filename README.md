# Playwright Validation Pipeline

> Why compilation is not validation — and how Playwright-driven evidence capture replaced "it builds, ship it"

A YAML-defined browser validation pipeline that exercises real UI flows through Playwright, captures screenshot evidence at every step, and produces structured reports. Built to enforce the principle that functional validation means running the actual app, not just checking that the code compiles.

## Architecture

```mermaid
flowchart LR
    A[YAML Suite<br/>Definition] --> B[Suite Loader<br/>& Validator]
    B --> C[Playwright<br/>Browser Launch]
    C --> D[Step Runner<br/>action + assertion]
    D --> E[Evidence Collector<br/>screenshots + logs]
    E --> F[Step Result<br/>pass / fail]
    F --> G[Validation Report<br/>JSON + evidence/]

    style C fill:#6366f1,color:#fff
    style E fill:#22d3ee,color:#000
```

## Quick Start

```bash
git clone https://github.com/krzemienski/playwright-validation-pipeline.git
cd playwright-validation-pipeline
pip install -e .
playwright install chromium
```

## Usage

```bash
# Run a validation suite from YAML
validate run suite.yaml --base-url http://localhost:3000

# Quick single-page validation
validate quick http://localhost:3000/dashboard --screenshot

# Generate a suite template
validate init my-feature --steps 5

# View a saved report
validate report evidence/report.json
```

### YAML Suite Format

```yaml
name: Dashboard Login Flow
base_url: http://localhost:3000
viewport_width: 1280
viewport_height: 720
headless: true
evidence_dir: evidence/login-flow
steps:
  - id: navigate-login
    name: Navigate to login page
    url: /login
    expected: "text:Sign In"
    capture_screenshot: true
  - id: fill-credentials
    name: Enter credentials
    action: fill
    selector: "#email"
    expected: "visible:#email"
  - id: submit-form
    name: Submit login form
    action: click
    selector: "button[type=submit]"
    expected: "url:/dashboard"
```

### Python API

```python
from validation.config import ValidationConfig
from validation.pipeline import ValidationPipeline
from validation.suite_loader import load_suite

suite = load_suite(Path("suite.yaml"))
config = ValidationConfig(base_url="http://localhost:3000")
pipeline = ValidationPipeline(config)

report = await pipeline.run(suite)
print(f"Pass rate: {report.pass_rate:.0%}")
print(f"Evidence: {report.evidence_paths}")
```

### Supported Actions

| Action | Description |
|--------|-------------|
| `click` | Click an element by selector |
| `fill` | Fill text into an input field |
| `type` | Type text character by character |
| `hover` | Hover over an element |
| `scroll` | Scroll the page or element |
| `wait` | Wait for a condition |
| `select` | Select a dropdown option |

### Assertion Types

| Prefix | Example | Checks |
|--------|---------|--------|
| `text:` | `text:Welcome` | Page contains text |
| `visible:` | `visible:#sidebar` | Element is visible |
| `url:` | `url:/dashboard` | URL matches pattern |
| `title:` | `title:Dashboard` | Page title matches |
| `count:` | `count:.card:3` | Element count matches |

## From the Blog

This is the companion repo for [Agentic Development #27: Playwright as a Validation Gate: Browser Evidence Over Build Success](https://agenticdevelopment.com/posts/post-27-playwright-validation-pipeline).

Key findings from the post:
- "It compiles" is the lowest bar — 73% of UI bugs survived successful builds
- Screenshot evidence at every step caught layout regressions that visual inspection missed
- YAML-defined suites made validation reproducible across team members
- The pipeline reduced false "done" claims from agents by requiring proof of functional behavior

## License

MIT
