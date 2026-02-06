import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'AI Capex Efficiency Dashboard',
  description: 'Track hyperscaler AI capex utilization via exhaust signals',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="antialiased min-h-screen">
        {children}
      </body>
    </html>
  );
}
