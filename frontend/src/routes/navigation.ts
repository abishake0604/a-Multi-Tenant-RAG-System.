import {
  LayoutDashboard,
  Building2,
  Files,
  BotMessageSquare,
  MessageCircle,
  ChartNoAxesCombined,
  CreditCard,
  Settings,
} from 'lucide-react'

export const workspace = [
  { path: '/dashboard', label: 'Overview', icon: LayoutDashboard },
  { path: '/companies', label: 'Companies', icon: Building2 },
  { path: '/documents', label: 'Documents', icon: Files },
  { path: '/chatbot', label: 'Chatbot Testing', icon: BotMessageSquare },
]

export const upcoming = [
  { path: '/whatsapp', label: 'WhatsApp Integration', icon: MessageCircle },
  { path: '/analytics', label: 'Usage Analytics', icon: ChartNoAxesCombined },
  { path: '/subscriptions', label: 'Subscriptions', icon: CreditCard },
  { path: '/settings', label: 'Settings', icon: Settings },
]
