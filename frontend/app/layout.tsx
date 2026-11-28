import "./styles.css";
export const metadata = {
  title: "FraudShield AI | Risk intelligence",
  description: "Local transaction review and model evaluation",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
