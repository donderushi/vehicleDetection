const ORDER = ["car", "motorcycle", "bus", "truck"];

export default function Counts({ total, counts, label = "vehicles" }) {
  return (
    <div className="counts">
      <div className="count total">
        <span className="num">{total}</span>
        <span className="lbl">{label}</span>
      </div>
      {ORDER.map((k) => (
        <div key={k} className={`count ${k}`}>
          <span className="num">{counts[k] || 0}</span>
          <span className="lbl">{k}s</span>
        </div>
      ))}
    </div>
  );
}
