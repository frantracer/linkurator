import axios from "axios";
import {apiPaths} from "../configuration";
import {AdminStatistics, AdminUser, ProviderCounts} from "../entities/Admin";

type ProviderCountsJson = {
  total: number;
  per_provider: Record<string, number>;
}

type AdminStatisticsJson = {
  users: {
    registered: number;
    active: number;
  };
  subscriptions: ProviderCountsJson;
  items: ProviderCountsJson;
}

type AdminUserJson = {
  uuid: string;
  username: string;
  first_name: string;
  last_name: string;
  email: string;
  avatar_url: string;
  is_admin: boolean;
  created_at: string;
  last_login_at: string;
}

const mapJsonToProviderCounts = (json: ProviderCountsJson): ProviderCounts => {
  return {
    total: json.total,
    perProvider: new Map(Object.entries(json.per_provider)),
  };
}

const mapJsonToAdminStatistics = (json: AdminStatisticsJson): AdminStatistics => {
  return {
    registeredUsers: json.users.registered,
    activeUsers: json.users.active,
    subscriptions: mapJsonToProviderCounts(json.subscriptions),
    items: mapJsonToProviderCounts(json.items),
  };
}

const mapJsonToAdminUser = (json: AdminUserJson): AdminUser => {
  return {
    id: json.uuid,
    username: json.username,
    firstName: json.first_name,
    lastName: json.last_name,
    email: json.email,
    avatarUrl: json.avatar_url,
    isAdmin: json.is_admin,
    createdAt: new Date(json.created_at),
    lastLoginAt: new Date(json.last_login_at),
  };
}

export async function getAdminStatistics(): Promise<AdminStatistics> {
  const {data} = await axios.get<AdminStatisticsJson>(apiPaths.adminStatistics(), {withCredentials: true});
  return mapJsonToAdminStatistics(data);
}

export async function searchUsers(username: string): Promise<AdminUser[]> {
  if (!username.trim()) {
    return [];
  }
  const {data} = await axios.get<AdminUserJson[]>(apiPaths.adminUsers(), {
    params: {username: username.trim()},
    withCredentials: true,
  });
  return data.map(mapJsonToAdminUser);
}

export async function getAdmins(): Promise<AdminUser[]> {
  const {data} = await axios.get<AdminUserJson[]>(apiPaths.adminAdmins(), {withCredentials: true});
  return data.map(mapJsonToAdminUser);
}

export async function grantAdmin(userId: string): Promise<void> {
  await axios.post(apiPaths.adminAdmin(userId), {}, {withCredentials: true});
}

export async function revokeAdmin(userId: string): Promise<void> {
  await axios.delete(apiPaths.adminAdmin(userId), {withCredentials: true});
}
