import { useState } from 'react'
import { apiFetch } from '../api/client'
import { ErrorMessage, Loading } from '../components/StateMessage'
import { useAuth } from '../hooks/useAuth'
import { useFetch } from '../hooks/useFetch'
import { flattenCategories, indentedName } from '../utils/categories'
import pageStyles from './Page.module.css'
import styles from './AdminPages.module.css'

// Shows one category and, by calling itself, all of its sub-categories.
function CategoryTree({ nodes, root = false }) {
  return (
    <ul className={root ? `${styles.tree} ${styles.treeRoot}` : styles.tree}>
      {nodes.map((node) => (
        <li key={node.id}>
          {node.name}
          {node.children.length > 0 && <CategoryTree nodes={node.children} />}
        </li>
      ))}
    </ul>
  )
}

// Admins manage categories: see the tree and add new ones.
export function CategoriesPage() {
  const { token } = useAuth()
  const { data: tree, loading, error, reload } = useFetch('/categories/tree')
  const [name, setName] = useState('')
  const [parentId, setParentId] = useState('')
  const [formError, setFormError] = useState(null)
  const [saved, setSaved] = useState('')
  const [saving, setSaving] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault()
    setSaved('')
    if (name.trim().length < 2) {
      setFormError({ message: 'Name must be at least 2 characters' })
      return
    }
    setFormError(null)
    setSaving(true)
    try {
      await apiFetch('/categories', {
        method: 'POST',
        token,
        body: { name, parent_id: parentId ? Number(parentId) : null },
      })
      setSaved(`Category "${name.trim()}" added.`)
      setName('')
      setParentId('')
      reload()
    } catch (problem) {
      setFormError(problem)
    } finally {
      setSaving(false)
    }
  }

  if (loading && !tree) return <Loading text="Loading categories..." />
  if (error) return <ErrorMessage error={error} onRetry={reload} />

  return (
    <section>
      <div className={pageStyles.header}>
        <h1>Categories</h1>
      </div>

      <div className={styles.grid}>
        <div className="card">
          <h2>Category tree</h2>
          <CategoryTree nodes={tree} root />
        </div>

        <div className="card">
          <h2>Add a category</h2>
          <form className={pageStyles.form} onSubmit={handleSubmit} noValidate>
            {saved && <p className={pageStyles.success}>{saved}</p>}
            {formError && <p className="field-error">{formError.message}</p>}
            <div>
              <label htmlFor="category-name">Name</label>
              <input
                id="category-name"
                maxLength={50}
                value={name}
                onChange={(event) => setName(event.target.value)}
              />
            </div>
            <div>
              <label htmlFor="category-parent">Parent (optional)</label>
              <select
                id="category-parent"
                value={parentId}
                onChange={(event) => setParentId(event.target.value)}
              >
                <option value="">None (top level)</option>
                {flattenCategories(tree).map((category) => (
                  <option key={category.id} value={category.id}>
                    {indentedName(category)}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <button type="submit" disabled={saving}>
                {saving ? 'Saving...' : 'Add category'}
              </button>
            </div>
          </form>
        </div>
      </div>
    </section>
  )
}
