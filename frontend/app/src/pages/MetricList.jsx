// Показатели карточки. Процент, множитель и цвет считает сервер:
// фронтенд их только отображает, чтобы цифры везде совпадали.
export default function MetricList({ metrics = [], compact = false }) {
  if (!metrics.length) return null;
  if (compact) {
    return (
      <div>
        {metrics.slice(0, 3).map((m, i) => (
          <div className="metric" key={i}>
            <span>{m.name}</span>
            <span className={`pct ${m.verdict}`}>{fmtPct(m.pct)}</span>
          </div>
        ))}
      </div>
    );
  }
  return (
    <table className="metrics">
      <thead>
        <tr><th>Показатель</th><th>Ед.</th><th>Было</th><th>Стало</th><th>Изменение</th><th>Эффект</th></tr>
      </thead>
      <tbody>
        {metrics.map((m, i) => (
          <tr key={i}>
            <td>{m.name}{m.is_key && ' ★'}{m.warning && <div className="warn">{m.warning}</div>}</td>
            <td>{m.unit}</td>
            <td>{fmtNum(m.before)}</td>
            <td>{fmtNum(m.after)}</td>
            <td className={`pct ${m.verdict}`}>{fmtPct(m.pct)}</td>
            <td>{m.multiplier ? `×${fmtNum(m.multiplier)}` : '—'}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export const fmtNum = (v) => {
  if (v === null || v === undefined || v === '') return '—';
  const n = Number(v);
  if (Number.isNaN(n)) return String(v);
  return n.toLocaleString('ru-RU', { maximumFractionDigits: 2 });
};

export const fmtPct = (v) => {
  if (v === null || v === undefined || v === '') return '—';
  const n = Number(v);
  if (Number.isNaN(n)) return String(v);
  return `${n > 0 ? '+' : ''}${n.toLocaleString('ru-RU', { maximumFractionDigits: 1 })} %`;
};
