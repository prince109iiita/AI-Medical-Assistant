import AuthForm from "@/components/auth/AuthForm";

export const metadata = {
  title: "Create Account — MedAssist AI",
  description: "Create your MedAssist AI account",
};

export default function RegisterPage() {
  return <AuthForm mode="register" />;
}
