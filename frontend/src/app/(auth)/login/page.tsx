import AuthForm from "@/components/auth/AuthForm";

export const metadata = {
  title: "Sign In — MedAssist AI",
  description: "Sign in to your MedAssist AI account",
};

export default function LoginPage() {
  return <AuthForm mode="login" />;
}
