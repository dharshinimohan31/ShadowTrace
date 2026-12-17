import type { ButtonHTMLAttributes, ReactNode } from "react";
import { Link } from "react-router-dom";

interface CyberButtonBaseProps {
  variant?: "primary" | "outline" | "ghost";
  size?: "sm" | "md" | "lg";
  children: ReactNode;
  className?: string;
}

type ButtonProps = CyberButtonBaseProps &
  ButtonHTMLAttributes<HTMLButtonElement> & {
    to?: undefined;
  };

type LinkProps = CyberButtonBaseProps & {
  to: string;
};

const sizeMap = {
  sm: "px-3.5 py-1.5 text-xs",
  md: "px-5 py-2.5 text-sm",
  lg: "px-7 py-3.5 text-base",
};

const variantMap = {
  primary: "st-glow-btn border border-[#FF5EB5]/50",
  outline: "st-outline-btn",
  ghost:
    "border border-white/10 bg-white/5 text-[#F8F5FA] hover:border-[#FF1685]/50 hover:bg-[#FF1685]/10",
};

export function CyberButton({
  variant = "primary",
  size = "md",
  children,
  className = "",
  to,
  ...rest
}: ButtonProps | LinkProps) {
  const classes = `inline-flex items-center justify-center gap-2 rounded-md font-heading font-bold uppercase tracking-[0.14em] transition cursor-pointer ${sizeMap[size]} ${variantMap[variant]} ${className}`;

  if (to !== undefined) {
    return (
      <Link to={to} className={classes}>
        {children}
      </Link>
    );
  }

  return (
    <button type="button" className={classes} {...rest}>
      {children}
    </button>
  );
}
