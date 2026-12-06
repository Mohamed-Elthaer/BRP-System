// BRP ERP Business Data MCP Server (stdio JSON-RPC)
// Read-only ERP data tools. Uses the same Mongo connection as the ERP.
const mongoose = require("mongoose");

const MONGO_URL = process.env.MONGO_URL || process.env.AGENT_MONGO_URL || "mongodb://127.0.0.1:27018/rest-ERP?directConnection=true";

let db = null;
async function connect() {
  if (db) return db;
  await mongoose.connect(MONGO_URL, { serverSelectionTimeoutMS: 5000 });
  db = mongoose.connection.db;
  return db;
}

function send(msg) {
  process.stdout.write(JSON.stringify(msg) + "\n");
}

const tools = [
  { name: "get_low_stock_items", description: "Get ingredients below minimum stock", inputSchema: { type: "object", properties: { limit: { type: "integer" } } } },
  { name: "get_inventory_value", description: "Get total inventory value", inputSchema: { type: "object", properties: {} } },
  { name: "get_inventory_summary", description: "Get inventory summary counts", inputSchema: { type: "object", properties: {} } },
  { name: "get_sales_summary", description: "Get sales summary (revenue, orders)", inputSchema: { type: "object", properties: { days: { type: "integer" } } } },
  { name: "get_expenses_summary", description: "Get expenses summary", inputSchema: { type: "object", properties: { days: { type: "integer" } } } },
  { name: "get_product_performance", description: "Get top products by quantity sold", inputSchema: { type: "object", properties: { limit: { type: "integer" } } } },
];

async function handleTool(name, args) {
  const d = await connect();
  const limit = Math.min(args.limit || 20, 100);
  const days = args.days || 30;
  const since = new Date(Date.now() - days * 86400000);
  switch (name) {
    case "get_low_stock_items": {
      const ingredients = await d.collection("ingredients").find({ isActive: true }).toArray();
      const balances = await d.collection("inventories").find({}).toArray();
      const bal = new Map(balances.map(b => [String(b.ingredient), b.quantity]));
      const low = ingredients.filter(i => (bal.get(String(i._id)) ?? 0) <= (i.minStock || 0))
        .slice(0, limit).map(i => ({ name: i.name, unit: i.unit, quantity: bal.get(String(i._id)) ?? 0, minStock: i.minStock }));
      return { low_stock_count: low.length, items: low };
    }
    case "get_inventory_value": {
      const ingredients = await d.collection("ingredients").find({ isActive: true }).toArray();
      const balances = await d.collection("inventories").find({}).toArray();
      const bal = new Map(balances.map(b => [String(b.ingredient), b.quantity]));
      let total = 0;
      for (const i of ingredients) total += (bal.get(String(i._id)) ?? 0) * (i.costPerUnit || 0);
      return { total_inventory_value: Math.round(total * 100) / 100, currency: "EGP" };
    }
    case "get_inventory_summary": {
      const ing = await d.collection("ingredients").countDocuments({ isActive: true });
      const inv = await d.collection("inventories").countDocuments({});
      return { active_ingredients: ing, inventory_records: inv };
    }
    case "get_sales_summary": {
      const orders = await d.collection("orders").find({ paymentStatus: "paid", paidAt: { $gte: since } }).toArray();
      const revenue = orders.reduce((s, o) => s + (o.total || 0), 0);
      return { revenue: Math.round(revenue * 100) / 100, paid_orders: orders.length, period_days: days };
    }
    case "get_expenses_summary": {
      const exps = await d.collection("expenses").find({ date: { $gte: since } }).toArray();
      const total = exps.reduce((s, e) => s + (e.amount || 0), 0);
      return { total_expenses: Math.round(total * 100) / 100, count: exps.length, period_days: days };
    }
    case "get_product_performance": {
      const orders = await d.collection("orders").find({ paymentStatus: "paid", paidAt: { $gte: since } }).toArray();
      const map = new Map();
      for (const o of orders) for (const i of (o.items || [])) {
        const k = i.name; const cur = map.get(k) || { name: k, qty: 0, revenue: 0 };
        cur.qty += i.quantity || 0; cur.revenue += (i.price || 0) * (i.quantity || 0); map.set(k, cur);
      }
      const arr = Array.from(map.values()).sort((a, b) => b.qty - a.qty).slice(0, limit);
      return { products: arr };
    }
    default:
      throw new Error("Unknown tool: " + name);
  }
}

async function main() {
  let buffer = "";
  process.stdin.setEncoding("utf8");
  process.stdin.on("data", async (chunk) => {
    buffer += chunk;
    const lines = buffer.split("\n");
    buffer = lines.pop();
    for (const line of lines) {
      if (!line.trim()) continue;
      let req;
      try { req = JSON.parse(line); } catch (e) { send({ jsonrpc: "2.0", id: null, error: { code: -32700, message: "Parse error" } }); continue; }
      const { id, method, params } = req;
      try {
        if (method === "initialize") {
          send({ jsonrpc: "2.0", id, result: { protocolVersion: "2025-03-26", capabilities: { tools: {} }, serverInfo: { name: "brp-erp-business-data", version: "0.1.0" } } });
        } else if (method === "notifications/initialized") {
          // no response
        } else if (method === "tools/list") {
          send({ jsonrpc: "2.0", id, result: { tools } });
        } else if (method === "tools/call") {
          const { name, arguments: args } = params || {};
          const result = await handleTool(name, args || {});
          send({ jsonrpc: "2.0", id, result: { content: [{ type: "text", text: JSON.stringify(result) }], isError: false } });
        } else {
          send({ jsonrpc: "2.0", id, error: { code: -32601, message: "Method not found" } });
        }
      } catch (e) {
        send({ jsonrpc: "2.0", id, error: { code: -32000, message: String(e.message || e) } });
      }
    }
  });
}

main().catch(e => { process.stderr.write(String(e)); process.exit(1); });