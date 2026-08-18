const PDFDocument = require('pdfkit');

/**
 * Streams a simple structured PDF report directly to the HTTP response.
 * `sections` is an array of { title, rows: [[label, value], ...] }.
 */
function streamReportPDF(res, { title, generatedAt = new Date(), sections = [] }) {
  const doc = new PDFDocument({ margin: 50 });

  res.setHeader('Content-Type', 'application/pdf');
  res.setHeader('Content-Disposition', `attachment; filename="${slugify(title)}.pdf"`);
  doc.pipe(res);

  doc.fontSize(18).text(title, { align: 'center' });
  doc.moveDown(0.3);
  doc.fontSize(10).fillColor('gray').text(`Generated: ${generatedAt.toISOString()}`, { align: 'center' });
  doc.fillColor('black').moveDown(1);

  sections.forEach((section) => {
    doc.fontSize(14).text(section.title, { underline: true });
    doc.moveDown(0.3);
    doc.fontSize(11);
    section.rows.forEach(([label, value]) => {
      doc.text(`${label}: `, { continued: true }).font('Helvetica-Bold').text(`${value}`).font('Helvetica');
    });
    doc.moveDown(1);
  });

  doc.end();
}

function slugify(text) {
  return String(text).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/(^-|-$)/g, '');
}

module.exports = { streamReportPDF };
