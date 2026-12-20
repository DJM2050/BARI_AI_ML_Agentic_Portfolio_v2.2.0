# BARI Technologies Brand Guidelines

**Version:** 1.0.0  
**Status:** Approved working system — public-facing master brand  
**Markets:** Global · Africa · Ethiopia  
**Master tagline:** Technology That Moves Business Forward.

## 1. Brand definition

BARI Technologies is the public-facing master brand for enterprise technology strategy, AI engineering, digital transformation, secure infrastructure and sector-specific technology solutions.

**Positioning:** AI-native enterprise technology and engineering company.

**Brand promise:** Connect strategic technology decisions with practical, secure and evidence-led engineering.

**Personality:** Intelligent, credible, precise, responsible, innovative and enterprise-ready.

## 2. Brand architecture

BARI Technologies is the master brand. Solution families are descriptive portfolio labels, not claims of separately incorporated subsidiaries:

- BARI AI — AI, machine learning and agentic systems
- BARI Digital — digital transformation and platforms
- BARI Telecom — telecom intelligence and network engineering
- BARI Cyber — cybersecurity and resilience
- BARI Health — digital health and health AI
- BARI Infrastructure — cloud, IT infrastructure and managed services

Cross-cutting capabilities: enterprise architecture, governance, security, research, quality assurance and operational assurance.

## 3. Messaging

**Corporate description:**  
BARI Technologies is an AI-native technology and engineering company focused on enterprise technology modernization, applied artificial intelligence, digital transformation and secure digital infrastructure. We connect technology strategy, enterprise architecture and practical engineering to address complex operational challenges with responsible governance and measurable outcomes.

**Voice:** Clear, technically credible, commercially relevant and evidence-led.

**Prefer:** engineered, tested, demonstrated, evaluated, governed, interoperable, secure-by-design.

**Avoid:** revolutionary, guaranteed, fully autonomous, production-ready or market-leading unless independently substantiated.

## 4. Visual identity

### Color tokens

| Token | Hex | Use |
|---|---|---|
| Midnight | #0B1426 | Primary dark background |
| Navy | #142B46 | Panels and surfaces |
| Cyan | #00C2D6 | Primary accent |
| Electric blue | #398BFF | Secondary accent |
| Silver | #A9B8C8 | Secondary text and lines |
| White | #F4F7FA | Light text and surfaces |
| Primary text | #172536 | Light-mode text |
| Secondary text | #536579 | Supporting text |
| Border | #DCE4EC | Light-mode borders |

Do not use cyan as small body text on white; use a darker accessible accent. Verify every foreground/background pair at actual rendered sizes against WCAG 2.2 AA (4.5:1 normal text; 3:1 large text and meaningful UI graphics).

### Typography

- Primary: Inter (headings and body)
- Technical labels: IBM Plex Mono
- Diagrams: Inter or IBM Plex Sans
- Use no more than two type families in one asset.

### Layout tokens

Use an 8-point spacing base: 4, 8, 16, 24, 32, 48, 64 px. Recommended card radius 12–16 px; corporate hero and large panels 20–24 px. Keep a consistent content grid and clear whitespace.

### Logo rules

Use the primary SVG on dark/light backgrounds with sufficient contrast. Preserve aspect ratio, clear space equal to at least the symbol's internal stroke width, and legibility at small sizes. Do not recolor, stretch, rotate, add effects or place over visually busy imagery. Use monochrome variants when color reproduction is limited.

## 5. Graphic language

- Use original architecture diagrams and real engineering evidence where possible.
- Use consistent stroke weights, node styles, arrowheads and labels.
- Separate sector visual language while retaining the corporate color system.
- Prefer static SVG/PNG diagrams for GitHub reliability; animation is optional and must have a static equivalent.
- Avoid decorative text embedded in raster images.
- Use consistent 16:9 project thumbnails and 3:1 to 16:5 hero compositions.
- Every image needs concise alt text; complex diagrams also need a nearby textual explanation.

## 6. Digital and GitHub usage

GitHub README rendering does not support arbitrary responsive CSS. Use simple HTML, tables, Markdown, SVG and images with explicit dimensions. Test SVG sanitization/rendering in GitHub. Do not depend on external fonts or scripts in README assets.

For websites, use responsive image sources (AVIF/WebP), srcset/sizes, intrinsic width/height, lazy loading below the fold, and object-fit with deliberate object-position. Avoid absolute positioning for core content.

## 7. Evidence and claims governance

Every portfolio item must be classified accurately:
1. Concept / design
2. Research prototype
3. Runnable demonstration
4. Automated-test-verified implementation
5. Independently validated solution
6. Production deployment
7. Measured customer outcome

Passing tests does not establish production deployment, clinical validation, carrier-grade readiness or customer impact. State datasets, evaluation scope, limitations and human approval boundaries.

## 8. Accessibility and QA

- WCAG 2.2 AA contrast for text and controls.
- Meaningful alt text; decorative images use empty alt only where supported and appropriate.
- Do not communicate status by color alone.
- Keep labels legible at mobile display sizes.
- Provide static alternatives for motion and avoid flashing.
- Validate at 320, 768, 1024 and 1440 px.
- Check crop, distortion, overlap, focus, keyboard use, reduced motion and image payload.
- Re-check after every significant content or design change.

## 9. Governance

The BARI executive brand owner approves master identity, positioning and public claims. Repository maintainers own technical accuracy. Domain leads approve sector-specific diagrams. Brand changes are recorded in CHANGELOG.md and asset updates in ASSET_REGISTER.md.
