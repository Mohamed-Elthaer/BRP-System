export const OBJECTIVES = [
  { value: "increase_profitability", label: "Increase profitability" },
  { value: "increase_revenue", label: "Increase revenue" },
  { value: "improve_pricing", label: "Improve pricing" },
  { value: "improve_menu_profitability", label: "Improve menu profitability" },
  { value: "reduce_operational_expenses", label: "Reduce operational expenses" },
  { value: "reduce_waste", label: "Reduce waste" },
  { value: "improve_inventory_efficiency", label: "Improve inventory efficiency" },
  { value: "research_competitors", label: "Research competitors" },
  { value: "explore_new_products", label: "Explore new products" },
  { value: "evaluate_marketing", label: "Evaluate marketing" },
  { value: "improve_delivery", label: "Improve delivery" },
  { value: "evaluate_expansion", label: "Evaluate expansion" },
  { value: "assess_risk", label: "Assess risk" },
];

export const detectObjective = (text) => {
  const t = (text || "").toLowerCase();
  if (/waste|leftover|spoil/i.test(t)) return "reduce_waste";
  if (/price|pricing/i.test(t)) return "improve_pricing";
  if (/expand|branch|location/i.test(t)) return "evaluate_expansion";
  if (/competitor/i.test(t)) return "research_competitors";
  if (/menu.*profit|profit.*menu/i.test(t)) return "improve_menu_profitability";
  if (/marketing|promotion|low.?demand/i.test(t)) return "evaluate_marketing";
  if (/revenue|sales/i.test(t)) return "increase_revenue";
  if (/expense|cost/i.test(t)) return "reduce_operational_expenses";
  if (/inventory|stock/i.test(t)) return "improve_inventory_efficiency";
  if (/delivery/i.test(t)) return "improve_delivery";
  if (/risk/i.test(t)) return "assess_risk";
  if (/new product|new category/i.test(t)) return "explore_new_products";
  return "increase_profitability";
};

export const buildAdvisorPayload = ({ businessId, question, objective, horizon, budget, currency, restaurantName, location, cuisine }) => ({
  request: {
    business_id: businessId,
    owner_request: question,
    objective,
    planning_horizon_days: Number(horizon) || 90,
    budget_amount: budget ? Number(budget) : null,
    currency: currency || "EGP",
    location: location || null,
    cuisine: cuisine || null,
  },
  context: {
    business_id: businessId,
    restaurant_name: restaurantName || null,
    location: location || null,
    cuisine: cuisine || null,
    currency: currency || "EGP",
  },
});