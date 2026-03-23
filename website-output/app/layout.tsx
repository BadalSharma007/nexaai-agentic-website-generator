import './globals.css';

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html suppressHydrationWarning={true} className="bg-[#080808] text-[#ffffff]" lang="en">
      <head>
        <title>NexaAI</title>
      </head>
      <body className="font-sans">
        {children}
      </body>
    </html>
  );
}
