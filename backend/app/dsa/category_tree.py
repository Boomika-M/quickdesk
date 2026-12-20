"""Category tree and recursion (requirement D8)."""

from app.dsa.frequency import count_by_category


class CategoryNode:
    """One category and the sub-categories directly under it."""

    def __init__(self, category_id, name):
        self.id = category_id
        self.name = name
        self.children = []


def build_category_tree(rows):
    """Turn flat (id, name, parent_id) rows into a tree.
    Returns the list of top-level categories (parent_id is None). The rows may
    come in any order, because every node is created before any is linked.
    """
    nodes = {
        category_id: CategoryNode(category_id, name) for category_id, name, _ in rows
    }
    roots = []
    for category_id, _name, parent_id in rows:
        node = nodes[category_id]
        if parent_id is None:
            roots.append(node)
        elif parent_id in nodes:
            nodes[parent_id].children.append(node)
        else:
            raise ValueError(
                f"Category {category_id} has an unknown parent {parent_id}"
            )
    return roots


def print_tree(nodes, depth=0):
    """Print the tree, two spaces of indentation for each level down."""
    for node in nodes:
        print("  " * depth + node.name)
        print_tree(node.children, depth + 1)  # recursive call: the sub-categories


def find_category(nodes, category_id):
    """Find a category anywhere in the tree, or return None."""
    for node in nodes:
        if node.id == category_id:
            return node
        found = find_category(node.children, category_id)
        if found is not None:
            return found
    return None


def count_tickets_in_branch(node, counts):
    """Tickets in this category plus all of its sub-categories.
    counts maps category id -> tickets directly in that category (see D4).
    """
    total = counts.get(node.id, 0)  # tickets in this category itself
    for child in node.children:
        total += count_tickets_in_branch(child, counts)  # recursive call
    return total


def count_tickets_for_category(nodes, category_id, tickets):
    """Convenience: count a category's branch straight from a list of tickets."""
    node = find_category(nodes, category_id)
    if node is None:
        return 0
    return count_tickets_in_branch(node, count_by_category(tickets))


def tree_to_dicts(nodes):
    """Nested dictionaries for JSON, used later by GET /api/categories/tree."""
    return [
        {"id": node.id, "name": node.name, "children": tree_to_dicts(node.children)}
        for node in nodes
    ]
