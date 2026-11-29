const { createCanvas } = require('canvas');
const fs = require('fs');
const path = require('path');
const { DOMParser } = require('@xmldom/xmldom');
const { SVG } = require('@svgdotjs/svg.js');

const sizes = [72, 96, 128, 144, 152, 192, 384, 512];
const svgPath = path.join(__dirname, '../public/icons/icon.svg');
const outDir = path.join(__dirname, '../public/icons');

const svgContent = fs.readFileSync(svgPath, 'utf-8');

sizes.forEach(size => {
  const canvas = createCanvas(size, size);
  const ctx = canvas.getContext('2d');

  ctx.fillStyle = '#1a1a2e';
  ctx.fillRect(0, 0, size, size);

  const scale = size / 128;
  ctx.scale(scale, scale);

  const drawIcon = (ctx) => {
    const gradient = ctx.createLinearGradient(0, 0, 128, 128);
    gradient.addColorStop(0, '#1a1a2e');
    gradient.addColorStop(1, '#2d2d44');

    ctx.fillStyle = gradient;
    roundRect(ctx, 0, 0, 128, 128, 28);
    ctx.fill();

    ctx.strokeStyle = '#e8e8e8';
    ctx.lineWidth = 6;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';

    ctx.beginPath();
    ctx.moveTo(32, 64);
    ctx.quadraticCurveTo(32, 40, 56, 40);
    ctx.quadraticCurveTo(80, 40, 80, 64);
    ctx.quadraticCurveTo(80, 88, 56, 88);
    ctx.quadraticCurveTo(32, 88, 32, 64);
    ctx.stroke();

    ctx.beginPath();
    ctx.moveTo(72, 64);
    ctx.quadraticCurveTo(72, 48, 88, 48);
    ctx.quadraticCurveTo(104, 48, 104, 64);
    ctx.quadraticCurveTo(104, 80, 88, 80);
    ctx.quadraticCurveTo(72, 80, 72, 64);
    ctx.stroke();

    ctx.beginPath();
    ctx.moveTo(56, 40);
    ctx.quadraticCurveTo(56, 24, 72, 24);
    ctx.quadraticCurveTo(88, 24, 88, 40);
    ctx.stroke();

    ctx.beginPath();
    ctx.moveTo(72, 88);
    ctx.quadraticCurveTo(72, 104, 88, 104);
    ctx.quadraticCurveTo(104, 104, 104, 88);
    ctx.stroke();

    ctx.fillStyle = '#e8e8e8';
    ctx.beginPath(); ctx.arc(44, 52, 3, 0, Math.PI * 2); ctx.fill();
    ctx.beginPath(); ctx.arc(44, 76, 3, 0, Math.PI * 2); ctx.fill();
    ctx.beginPath(); ctx.arc(96, 52, 3, 0, Math.PI * 2); ctx.fill();
    ctx.beginPath(); ctx.arc(96, 76, 3, 0, Math.PI * 2); ctx.fill();
  };

  function roundRect(ctx, x, y, w, h, r) {
    ctx.beginPath();
    ctx.moveTo(x + r, y);
    ctx.lineTo(x + w - r, y);
    ctx.quadraticCurveTo(x + w, y, x + w, y + r);
    ctx.lineTo(x + w, y + h - r);
    ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
    ctx.lineTo(x + r, y + h);
    ctx.quadraticCurveTo(x, y + h, x, y + h - r);
    ctx.lineTo(x, y + r);
    ctx.quadraticCurveTo(x, y, x + r, y);
    ctx.closePath();
  }

  drawIcon(ctx);

  const buffer = canvas.toBuffer('image/png');
  fs.writeFileSync(path.join(outDir, `icon-${size}.png`), buffer);
  console.log(`Generated icon-${size}.png`);
});

console.log('All icons generated!');