import type { Metadata } from "next";
import { AppHeader } from "@/components/app-header";
import { Toaster } from "@/components/ui/sonner";
import { StoreProvider } from "@/store/provider";
import "./globals.css";

export const metadata: Metadata = {
  title: "KnowledgeOS",
  description: "Multi-tenant enterprise AI knowledge platform",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-background text-foreground">
        <StoreProvider>
          <AppHeader />
          <main className="mx-auto max-w-6xl px-6 py-8">{children}</main>
          <Toaster />
        </StoreProvider>
      </body>
    </html>
  );
}
