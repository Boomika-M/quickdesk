// Where each role lands after logging in, and when it opens "/".
export function homeFor(user) {
  return user.role === 'employee' ? '/tickets' : '/agent'
}
