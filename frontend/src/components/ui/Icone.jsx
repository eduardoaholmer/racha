import {
  Briefcase,
  Building2,
  Car,
  CreditCard,
  Droplet,
  Flame,
  Gift,
  GraduationCap,
  HardHat,
  Heart,
  House,
  KeyRound,
  PiggyBank,
  Plane,
  ShoppingCart,
  Smartphone,
  Tag,
  TrendingUp,
  Utensils,
  Wallet,
  Wifi,
  Zap,
} from "lucide-react";

/** Ícones que uma categoria pode usar (mesma lista do backend). */
export const ICONES = {
  home: { componente: House, nome: "Casa" },
  key: { componente: KeyRound, nome: "Chave" },
  building: { componente: Building2, nome: "Prédio" },
  zap: { componente: Zap, nome: "Energia" },
  wifi: { componente: Wifi, nome: "Internet" },
  "credit-card": { componente: CreditCard, nome: "Cartão" },
  droplet: { componente: Droplet, nome: "Água" },
  flame: { componente: Flame, nome: "Gás" },
  car: { componente: Car, nome: "Carro" },
  "shopping-cart": { componente: ShoppingCart, nome: "Mercado" },
  utensils: { componente: Utensils, nome: "Comida" },
  heart: { componente: Heart, nome: "Saúde" },
  "piggy-bank": { componente: PiggyBank, nome: "Reserva" },
  "graduation-cap": { componente: GraduationCap, nome: "Educação" },
  briefcase: { componente: Briefcase, nome: "Trabalho" },
  gift: { componente: Gift, nome: "Presente" },
  plane: { componente: Plane, nome: "Viagem" },
  smartphone: { componente: Smartphone, nome: "Celular" },
  "hard-hat": { componente: HardHat, nome: "Obra" },
  tag: { componente: Tag, nome: "Etiqueta" },
  wallet: { componente: Wallet, nome: "Carteira" },
  "trending-up": { componente: TrendingUp, nome: "Renda" },
};

export function IconeCategoria({ nome, size = 16, ...resto }) {
  const Componente = ICONES[nome]?.componente ?? Tag;
  return <Componente size={size} aria-hidden="true" {...resto} />;
}
