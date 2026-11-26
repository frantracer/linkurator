export type ProviderCounts = {
  total: number;
  perProvider: Map<string, number>;
}

export type AdminStatistics = {
  registeredUsers: number;
  activeUsers: number;
  subscriptions: ProviderCounts;
  items: ProviderCounts;
}

export type AdminUser = {
  id: string;
  username: string;
  firstName: string;
  lastName: string;
  email: string;
  avatarUrl: string;
  isAdmin: boolean;
  createdAt: Date;
  lastLoginAt: Date;
}
