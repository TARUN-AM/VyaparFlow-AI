import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = { title: 'VyaparFlow AI', description: 'Understand. Validate. Suggest. Complete.' };

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body>{children}</body></html>;
}
