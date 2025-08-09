"use client";
import { useEffect, useState } from "react";

type Item = { id: string; title: string; description?: string | null; done: boolean };
const API = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

export default function Home() {
  const [items, setItems] = useState<Item[]>([]);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");

  async function load() {
    const res = await fetch(`${API}/items`);
    const data = await res.json();
    setItems(data);
  }

  useEffect(() => { load(); }, []);

  async function addItem(e: React.FormEvent) {
    e.preventDefault();
    if (!title.trim()) return;
    await fetch(`${API}/items`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title, description }),
    });
    setTitle(""); setDescription("");
    await load();
  }

  async function toggleDone(item: Item) {
    await fetch(`${API}/items/${item.id}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ done: !item.done }),
    });
    await load();
  }

  async function remove(id: string) {
    await fetch(`${API}/items/${id}`, { method: "DELETE" });
    await load();
  }

  return (
    <main style={{ maxWidth: 780, margin: "2rem auto", padding: 16 }}>
      <h1>CRUD con Next.js + FastAPI + MongoDB Atlas</h1>

      <form onSubmit={addItem} style={{ display: "grid", gap: 8, margin: "1rem 0" }}>
        <input placeholder="Título" value={title} onChange={e => setTitle(e.target.value)} />
        <textarea placeholder="Descripción" value={description} onChange={e => setDescription(e.target.value)} />
        <button type="submit">Agregar</button>
      </form>

      <ul style={{ listStyle: "none", padding: 0, display: "grid", gap: 8 }}>
        {items.map(it => (
          <li key={it.id} style={{ border: "1px solid #ccc", padding: 12, borderRadius: 8, display: "grid", gap: 4 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <strong style={{ textDecoration: it.done ? "line-through" : "none" }}>{it.title}</strong>
              <div style={{ display: "flex", gap: 8 }}>
                <button onClick={() => toggleDone(it)}>{it.done ? "Marcar pendiente" : "Marcar hecho"}</button>
                <button onClick={() => remove(it.id)}>Eliminar</button>
              </div>
            </div>
            {it.description && <small>{it.description}</small>}
          </li>
        ))}
      </ul>
    </main>
  );
}