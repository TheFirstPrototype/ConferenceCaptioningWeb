# Business card (Saamer Mansoor)

Event-agnostic, 3.5 x 2 in trim, 0.125 in bleed (page 3.75 x 2.25 in), 0.125 in safe margin inside trim (0.25 in from page edge).

- `index.html`: source for both sides. Edit `{EMAIL}` and `{PHONE}` on the back. Press G to show trim and safe guides (preview only). Add `?print` for the clean export layout.
- `card-print-3.75x2.25in.pdf`: front (page 1) and back (page 2), vector, with bleed. Made with headless Chrome `--print-to-pdf`; re-export after editing the placeholders.
- `card-front-300dpi.png`, `card-back-300dpi.png`: previews at 300 dpi (1125 x 675 px, with bleed). Playwright `screenshot` of `#front` / `#back` at `deviceScaleFactor 3.125`.
- `qr-demo.svg`: level H QR for `https://conferencecaptioning.com/demo/?utm_source=card&utm_medium=print&utm_campaign=conference-card`. `/demo/` keeps incoming utm tags (see `demo/index.html`).
- Background: blurred event photo from the banner (`bg-front.jpg`, `bg-back.jpg` are the left and right parts of `../aes-2026/backdrop-3x8ft/bg.jpg`), heavy navy overlay on the back so small text stays plain.
- Front is styled like a live caption (dark caption bars, one word highlighted); back reuses the speech-bubble shape for the QR tile and name bar. No "Trusted by" row (it did not fit at 8 pt minimum), no prices, no event name or date.
