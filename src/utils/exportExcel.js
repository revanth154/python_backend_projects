const ExcelJS = require('exceljs');

/**
 * Streams a workbook to the HTTP response. `sheets` is an array of
 * { name, columns: [{ header, key, width }], rows: [{...}] }.
 */
async function streamReportExcel(res, { title, sheets = [] }) {
  const workbook = new ExcelJS.Workbook();
  workbook.creator = 'HRMS Dashboard & Analytics';
  workbook.created = new Date();

  sheets.forEach((sheetDef) => {
    const sheet = workbook.addWorksheet(sheetDef.name);
    sheet.columns = sheetDef.columns;
    sheet.getRow(1).font = { bold: true };
    sheetDef.rows.forEach((row) => sheet.addRow(row));
    sheet.columns.forEach((col) => {
      col.width = col.width || 20;
    });
  });

  res.setHeader('Content-Type', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet');
  res.setHeader('Content-Disposition', `attachment; filename="${slugify(title)}.xlsx"`);

  await workbook.xlsx.write(res);
  res.end();
}

function slugify(text) {
  return String(text).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/(^-|-$)/g, '');
}

module.exports = { streamReportExcel };
