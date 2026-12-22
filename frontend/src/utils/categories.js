// Turn the nested category tree from GET /api/categories/tree into a flat
// list for a <select>, keeping the depth so sub-categories can be indented.
// Recursive, like the tree functions on the server (D8).
export function flattenCategories(nodes, depth = 0) {
  return nodes.flatMap((node) => [
    { id: node.id, name: node.name, depth },
    ...flattenCategories(node.children, depth + 1),
  ])
}

// "Battery" at depth 2 -> "    Battery" (non-breaking spaces show in <option>).
export function indentedName(category) {
  return `${'\u00a0\u00a0\u00a0\u00a0'.repeat(category.depth)}${category.name}`
}
