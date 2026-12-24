const pptxgen = require('pptxgenjs');
const html2pptx = require('./kimi-skills/pptx/scripts/html2pptx');

async function build() {
  const pptx = new pptxgen();
  pptx.layout = 'LAYOUT_16x9';
  pptx.author = 'Vaswani et al. — deck generated with pptx skill';
  pptx.title = 'Attention Is All You Need';

  for (let i = 1; i <= 8; i++) {
    await html2pptx(`slides/slide${String(i).padStart(2, '0')}.html`, pptx);
  }

  // Slide 9: EN-DE BLEU comparison (Table 2, p.8)
  const { slide: s9, placeholders: ph9 } = await html2pptx('slides/slide09.html', pptx);
  const bleu = ph9.find(p => p.id === 'bleu-chart');
  s9.addChart(pptx.charts.BAR, [{
    name: 'BLEU (EN-DE)',
    labels: ['ByteNet', 'GNMT+RL', 'ConvS2S', 'MoE', 'GNMT+RL ens.', 'ConvS2S ens.', 'TF base', 'TF big'],
    values: [23.75, 24.6, 25.16, 26.03, 26.30, 26.36, 27.3, 28.4]
  }], {
    ...bleu,
    barDir: 'col',
    chartColors: ['9AA6C4', '9AA6C4', '9AA6C4', '9AA6C4', '7C89AF', '7C89AF', '2C3E6B', 'E8A33D'],
    showLegend: false,
    showValue: true,
    dataLabelPosition: 'outEnd',
    dataLabelColor: '232A3B',
    dataLabelFontSize: 8,
    valAxisMinVal: 22,
    valAxisMaxVal: 30,
    valAxisMajorUnit: 2,
    showCatAxisTitle: true,
    catAxisTitle: 'Model (WMT 2014 EN-DE)',
    showValAxisTitle: true,
    valAxisTitle: 'BLEU',
    catAxisLabelRotate: 45,
    catAxisLabelFontSize: 8,
    valAxisLabelFontSize: 8
  });

  // Slide 10: heads vs dev BLEU (Table 3A, p.9)
  const { slide: s10, placeholders: ph10 } = await html2pptx('slides/slide10.html', pptx);
  const heads = ph10.find(p => p.id === 'heads-chart');
  s10.addChart(pptx.charts.LINE, [{
    name: 'Dev BLEU',
    labels: ['1', '4', '8', '16', '32'],
    values: [24.9, 25.5, 25.8, 25.4, 25.1]
  }], {
    ...heads,
    chartColors: ['2C3E6B'],
    lineSize: 3,
    lineDataSymbol: 'circle',
    lineDataSymbolSize: 8,
    showLegend: false,
    showValue: true,
    dataLabelPosition: 't',
    dataLabelColor: '232A3B',
    dataLabelFontSize: 9,
    valAxisMinVal: 24.5,
    valAxisMaxVal: 26.2,
    valAxisMajorUnit: 0.5,
    showCatAxisTitle: true,
    catAxisTitle: 'Number of attention heads h',
    showValAxisTitle: true,
    valAxisTitle: 'Dev BLEU (newstest2013)',
    catAxisLabelFontSize: 9,
    valAxisLabelFontSize: 8
  });

  for (let i = 11; i <= 12; i++) {
    await html2pptx(`slides/slide${String(i).padStart(2, '0')}.html`, pptx);
  }

  await pptx.writeFile({ fileName: 'output/attention-is-all-you-need.pptx' });
  console.log('deck written');
}

build().catch(e => { console.error(e); process.exit(1); });
