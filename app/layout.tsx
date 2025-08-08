import type { Metadata } from "next";
import "../styles/terminal.css";

export const metadata: Metadata = {
  title: "Sorare Professional Terminal",
  description: "专业足球卡牌交易终端",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="zh" className="terminal-base">
      <body className="terminal-base">
        {children}
      </body>
    </html>
  );
}