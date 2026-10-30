/**
 * 「カゴ落ちメール」シートに翌月分（○年○月の月別行＋日別行）を追加する
 * ボタン（図形）に addNextMonth_Kagoochi を割り当てて使う
 * ※ Apps Script プロジェクトの「翌月表追加.gs」に追記して使用
 */
function addNextMonth_Kagoochi() {
  const SHEET_NAME = 'カゴ落ちメール';
  const LAST_COL = 14; // A〜N列（Nはメモ）
  const ss = SpreadsheetApp.getActive();
  const sh = ss.getSheetByName(SHEET_NAME);
  const ui = SpreadsheetApp.getUi();
  const tz = ss.getSpreadsheetTimeZone();
  if (!sh) { ui.alert('「' + SHEET_NAME + '」シートが見つかりません'); return; }

  // 1. B列から最後の「日別」行と「月別」行を探す
  const colB = sh.getRange(1, 2, sh.getLastRow(), 1).getValues().map(r => r[0]);
  const lastDaily = colB.lastIndexOf('日別') + 1;
  const lastMonthly = colB.lastIndexOf('月別') + 1;
  if (lastDaily < 1 || lastMonthly < 1) { ui.alert('B列に「日別」「月別」の行が見つかりません'); return; }

  // 2. 最後の日別行の日付から翌月を計算（シートのタイムゾーン基準）
  const lastDate = sh.getRange(lastDaily, 3).getValue();
  if (!(lastDate instanceof Date)) { ui.alert('C列の日付が読み取れません'); return; }
  const ym = Utilities.formatDate(lastDate, tz, 'yyyy/M').split('/');
  let y = Number(ym[0]), m = Number(ym[1]) + 1;
  if (m === 13) { y++; m = 1; }
  const days = new Date(y, m, 0).getDate();
  const label = y + '年' + m + '月';

  // 3. 二重追加防止
  const colA = sh.getRange(1, 1, sh.getLastRow(), 1).getDisplayValues().map(r => r[0]);
  if (colA.indexOf(label) >= 0) { ui.alert(label + ' の行はすでにあります'); return; }
  const ok = ui.alert(label + '分（' + days + '日）を追加しますか？', ui.ButtonSet.OK_CANCEL);
  if (ok !== ui.Button.OK) return;

  // 4. 月別行＋日別行を最後の日別行の下に挿入し、前月の行から書式・数式をコピー
  const monthRow = lastDaily + 1;
  const firstDay = monthRow + 1;
  sh.insertRowsAfter(lastDaily, days + 1);
  sh.getRange(lastMonthly, 1, 1, LAST_COL).copyTo(sh.getRange(monthRow, 1, 1, LAST_COL));
  sh.getRange(lastDaily, 1, 1, LAST_COL).copyTo(sh.getRange(firstDay, 1, days, LAST_COL));

  // 5. 月別行：期間・開始日・終了日を書き換え、開封数（手入力）を空に
  sh.getRange(monthRow, 1).setValue(label);
  sh.getRange(monthRow, 3, 1, 2).setValues([[new Date(y, m - 1, 1), new Date(y, m - 1, days)]]);
  sh.getRange(monthRow, 7).clearContent();
  sh.getRange(monthRow, LAST_COL).setValue('開封数は月末にMessagingで期間を指定して更新');

  // 6. 日別行：日付を入れ、入力欄（送信数・開封数・クリック数・注文数・売上・メモ）を空に
  const dates = [];
  for (let d = 1; d <= days; d++) dates.push([new Date(y, m - 1, d)]);
  sh.getRange(firstDay, 3, days, 1).setValues(dates);
  [5, 7, 9, 10, 12, LAST_COL].forEach(c => sh.getRange(firstDay, c, days, 1).clearContent());

  sh.setActiveRange(sh.getRange(firstDay, 5));
  ui.alert(label + '分を追加しました');
}
