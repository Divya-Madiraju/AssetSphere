export function hasPermission(permissions: string[] | undefined, permission: string): boolean {
  if (!permissions || permissions.length === 0) return false;
  return permissions.includes(permission);
}

export function hasAnyPermission(
  permissions: string[] | undefined,
  required: string[]
): boolean {
  if (!permissions || permissions.length === 0) return false;
  return required.some((perm) => permissions.includes(perm));
}

export function formatRoleLabel(role: string): string {
  return role
    .split("_")
    .map((part) => (part ? part[0].toUpperCase() + part.slice(1) : ""))
    .join(" ");
}
