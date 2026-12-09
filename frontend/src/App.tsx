import { useCallback, useEffect, useState } from "react";
import {
  AudioLines,
  ClipboardList,
  FlaskConical,
  Layers3,
  Package,
  RefreshCw,
} from "lucide-react";
import { api } from "./api/client";
import type { Health, Inventory } from "./types";
import OrderDesk from "./pages/OrderDesk";
import StockPanel from "./pages/StockPanel";
import NoiseLab from "./pages/NoiseLab";
const pages = [
  { name: "Order desk", icon: ClipboardList },
  { name: "Stock panel", icon: Package },
  { name: "Noise lab", icon: FlaskConical },
];
const subtitles = [
  "Review Tamil and Tanglish material orders before confirming.",
  "Browse the trial catalog, prices and available quantities.",
  "Inspect speech recognition measurements from labeled recordings.",
];
export default function App() {
  const [page, setPage] = useState(0),
    [stock, setStock] = useState<Inventory | null>(null),
    [health, setHealth] = useState<Health | null>(null);
  const [error, setError] = useState(""),
    [loading, setLoading] = useState(true);
  const refresh = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [inventory, status] = await Promise.all([
        api.stock(),
        api.health(),
      ]);
      setStock(inventory);
      setHealth(status);
    } catch {
      setError("The server is taking a little longer to connect.");
    } finally {
      setLoading(false);
    }
  }, []);
  useEffect(() => {
    void refresh();
  }, [refresh]);
  useEffect(() => {
    document.title = pages[page].name + " · BuildVoice";
  }, [page]);
  return (
    <>
      <header>
        <div className="head-inner">
          <a className="brand" href="#desk" onClick={() => setPage(0)}>
            <span className="brand-icon">
              <Layers3 size={24} />
            </span>
            BuildVoice
          </a>
          <nav aria-label="Workspace">
            {pages.map(({ name, icon: Icon }, i) => (
              <button
                key={name}
                aria-current={i === page ? "page" : undefined}
                className={i === page ? "selected" : ""}
                onClick={() => setPage(i)}
              >
                <Icon size={17} />
                {name}
              </button>
            ))}
          </nav>
          <span className="trial">
            <i /> Public trial
          </span>
        </div>
      </header>
      <main>
        <div className="page-title">
          <div>
            <p className="eyebrow">
              <span className="rule" /> BUILDING MATERIALS
            </p>
            <h1>{pages[page].name}</h1>
            <p>{subtitles[page]}</p>
          </div>
          <div className="lang">
            <AudioLines size={17} /> தமிழ் <span>/</span> Tanglish
          </div>
        </div>
        {(!stock || error) && (
          <div className="notice" role="status">
            {error ||
              "Connecting to the order desk. The free server may take a minute to wake up."}
            {error && (
              <button onClick={refresh} disabled={loading}>
                <RefreshCw size={15} /> Retry
              </button>
            )}
          </div>
        )}
        {page === 0 && (
          <OrderDesk
            stock={stock}
            health={health}
            refresh={refresh}
            openStock={() => setPage(1)}
          />
        )}
        {page === 1 && <StockPanel products={stock?.products ?? []} />}
        {page === 2 && <NoiseLab />}
      </main>
      <footer>
        <span>BuildVoice</span> Family shop trial · Sample inventory and
        customer balances
      </footer>
    </>
  );
}
