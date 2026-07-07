/**
 * Excel 导入导出，基于 SheetJS（xlsx）。
 *
 * 导出：exportToExcel({ headers, rows, filename })
 *   headers: [{ label: '客户名称', key: 'name' }, ...]  → 第一行表头
 *   rows:    对象数组（接口返回的 items 直接可用）
 *
 * 导入：parseExcel(file) → Promise<对象数组>
 *   第一行作为 key（建议模板表头直接用字段名，或导入后自行映射）
 */
import * as XLSX from 'xlsx';

export function exportToExcel({ headers, rows, filename = 'export.xlsx', sheetName = 'Sheet1' }) {
  // 对象数组 → 二维数组（按 headers 顺序取值，保证列序稳定）
  const head = headers.map(h => h.label);
  const body = rows.map(row => headers.map(h => {
    const value = typeof h.render === 'function' ? h.render(row) : row[h.key];
    return value ?? '';
  }));

  const sheet = XLSX.utils.aoa_to_sheet([head, ...body]);
  // 自适应列宽：取表头与内容的最大显示宽度（中文按 2 字符估算）
  const displayWidth = text => String(text).split('').reduce((w, ch) => w + (ch.charCodeAt(0) > 255 ? 2 : 1), 0);
  sheet['!cols'] = head.map((h, i) => ({
    wch: Math.min(40, Math.max(displayWidth(h), ...body.map(r => displayWidth(r[i]))) + 2)
  }));

  const book = XLSX.utils.book_new();
  XLSX.utils.book_append_sheet(book, sheet, sheetName);
  XLSX.writeFile(book, filename);
}

export function parseExcel(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = event => {
      try {
        const book = XLSX.read(event.target.result, { type: 'array' });
        const sheet = book.Sheets[book.SheetNames[0]];
        // defval: '' 保证空单元格也有字段，不然对象缺 key
        resolve(XLSX.utils.sheet_to_json(sheet, { defval: '' }));
      } catch (e) {
        reject(new Error(`Excel 解析失败：${e.message}`));
      }
    };
    reader.onerror = () => reject(new Error('文件读取失败'));
    reader.readAsArrayBuffer(file);
  });
}
