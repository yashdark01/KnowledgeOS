import { AppHeader } from "@/components/app-header";
import { verifySession } from "@/lib/dal";

/**
 * Private route group layout — server-side DAL defense-in-depth verification.
 * Any unauthenticated or expired session redirects to `/sign-in`.
 */
export default async function PrivateAppLayout({ children }: { children: React.ReactNode }) {
  const user = await verifySession();
  return (
    <>
      <AppHeader initialUser={user} />
      <main className="mx-auto max-w-6xl px-6 py-8">{children}</main>
    </>
  );
}
