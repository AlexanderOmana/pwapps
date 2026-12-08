import { getStore } from '@netlify/blobs';

const CORS = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Methods': 'GET,POST,PATCH,DELETE,OPTIONS',
  'Access-Control-Allow-Headers': 'Content-Type',
};
const json = (data, status = 200) =>
  new Response(JSON.stringify(data), { status, headers: { 'Content-Type': 'application/json', ...CORS } });

export default async (req) => {
  if (req.method === 'OPTIONS') return new Response(null, { headers: CORS });
  const store = getStore('presupuestos');

  if (req.method === 'GET') {
    const { blobs } = await store.list({ paginate: false });
    const items = await Promise.all(blobs.map((b) => store.get(b.key, { type: 'json' }).catch(() => null)));
    const list = items.filter(Boolean).sort((a, b) => (b.creado || '').localeCompare(a.creado || ''));
    return json({ presupuestos: list });
  }

  if (req.method === 'DELETE') {
    const id = new URL(req.url).searchParams.get('id');
    if (!id) return json({ error: 'falta id' }, 400);
    await store.delete(id);
    return json({ ok: true });
  }

  const body = await req.json().catch(() => null);
  if (!body) return json({ error: 'JSON inválido' }, 400);

  if (req.method === 'POST') {
    const id = 'p-' + Date.now().toString(36) + '-' + Math.random().toString(36).slice(2, 6);
    const p = { id, creado: new Date().toISOString().slice(0, 10), ...body };
    await store.setJSON(id, p);
    return json(p, 201);
  }

  if (req.method === 'PATCH') {
    const cur = await store.get(body.id, { type: 'json' });
    if (!cur) return json({ error: 'no existe' }, 404);
    const merged = { ...cur, ...body };
    await store.setJSON(id, merged);
    return json(merged);
  }

  return json({ error: 'method not allowed' }, 405);
};

export const config = { path: '/api/presupuestos' };
