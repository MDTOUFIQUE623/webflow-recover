# webflow-recover

Recover a locally editable copy of a published Webflow site.

## Features

- Extracts and downloads all assets (images, CSS, JS, fonts, videos)
- Rewrites HTML and CSS to use local paths
- Concurrent downloads (50 parallel connections)
- Detects duplicate assets
- Generates recovery manifest

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### From local HTML file

```bash
python recover.py input/index.html --output output
```

### From URL

```bash
python recover.py https://example.webflow.io --output recovered-site
```

## Output Structure

```
output/
├── index.html
├── manifest.json
├── css/
│   └── *.css
├── js/
│   └── *.js
├── images/
│   └── *.png, *.jpg, *.svg, etc.
├── fonts/
│   └── *.woff, *.woff2, etc.
└── videos/
    └── *.mp4, *.webm, etc.
```

## Manifest Format

```json
{
  "downloaded": 231,
  "failed": 2,
  "rewritten": 227,
  "duplicates": 14,
  "total": 233
}
```

## Supported Assets

- **Images**: png, jpg, jpeg, svg, webp, gif, ico
- **Videos**: mp4, webm
- **Fonts**: woff, woff2, ttf, otf
- **Stylesheets**: css
- **Scripts**: js
- **JSON**: json