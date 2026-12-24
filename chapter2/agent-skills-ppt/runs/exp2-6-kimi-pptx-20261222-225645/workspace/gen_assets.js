const sharp = require('sharp');

async function main() {
  // Cover background: diagonal deep-indigo gradient with subtle amber glow
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="810">
    <defs>
      <linearGradient id="g" x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" stop-color="#141C33"/>
        <stop offset="55%" stop-color="#1E2A4A"/>
        <stop offset="100%" stop-color="#2C3E6B"/>
      </linearGradient>
      <radialGradient id="glow" cx="85%" cy="15%" r="60%">
        <stop offset="0%" stop-color="#E8A33D" stop-opacity="0.28"/>
        <stop offset="100%" stop-color="#E8A33D" stop-opacity="0"/>
      </radialGradient>
    </defs>
    <rect width="100%" height="100%" fill="url(#g)"/>
    <rect width="100%" height="100%" fill="url(#glow)"/>
  </svg>`;
  await sharp(Buffer.from(svg)).png().toFile('assets/cover-bg.png');

  // Thin closing band gradient
  const band = `<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="120">
    <defs>
      <linearGradient id="b" x1="0%" y1="0%" x2="100%" y2="0%">
        <stop offset="0%" stop-color="#1E2A4A"/>
        <stop offset="100%" stop-color="#2C3E6B"/>
      </linearGradient>
    </defs>
    <rect width="100%" height="100%" fill="url(#b)"/>
  </svg>`;
  await sharp(Buffer.from(band)).png().toFile('assets/band.png');
  console.log('assets done');
}
main().catch(e => { console.error(e); process.exit(1); });
