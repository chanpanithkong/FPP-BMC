import type { Metadata } from "next";
import "./globals.css";
import { AuthProvider } from "@/components/auth-provider";
import { MarketplaceShell } from "@/components/marketplace-shell";

export const metadata: Metadata = {
  title: { default: "KampuFarm Marketplace", template: "%s · KampuFarm" },
  description: "Verified Cambodian agricultural marketplace for farmers, cooperatives, and buyers",
};

const themeScript = `try{var t=localStorage.getItem("kf_web_theme");if(t)document.documentElement.dataset.theme=t;var x=localStorage.getItem("kf_web_text");if(x&&x!=="md")document.documentElement.dataset.text=x}catch(e){}`;

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeScript }} />
      </head>
      <body>
        <AuthProvider>
          <MarketplaceShell>{children}</MarketplaceShell>
        </AuthProvider>
      </body>
    </html>
  );
}
