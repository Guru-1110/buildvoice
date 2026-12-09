import { useState } from "react";
import { Search } from "lucide-react";
import { money, type Product } from "../types";
export default function StockPanel({ products }: { products: Product[] }) {
  const [query, setQuery] = useState(""),
    [category, setCategory] = useState("");
  const rows = products.filter(
    (p) =>
      (!category || p.category === category) &&
      (p.name + " " + p.sku + " " + p.tamil)
        .toLowerCase()
        .includes(query.toLowerCase()),
  );
  return (
    <section className="card">
      <div className="stock-tools">
        <div className="search">
          <Search size={18} />
          <input
            aria-label="Search materials"
            placeholder="Search materials or SKU"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </div>
        <select
          aria-label="Material category"
          value={category}
          onChange={(e) => setCategory(e.target.value)}
        >
          <option value="">All categories</option>
          {[...new Set(products.map((p) => p.category))].sort().map((c) => (
            <option key={c}>{c}</option>
          ))}
        </select>
      </div>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Material</th>
              <th>Category</th>
              <th>Price / unit</th>
              <th>Available</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((p) => (
              <tr key={p.sku}>
                <td>
                  <strong>{p.name}</strong>
                  <small>
                    {p.tamil} · {p.sku}
                  </small>
                </td>
                <td>{p.category}</td>
                <td>
                  {money(p.price)} / {p.unit}
                </td>
                <td>
                  {p.stock} {p.unit}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!rows.length && <p>No matching materials.</p>}
    </section>
  );
}
