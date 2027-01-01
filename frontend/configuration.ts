function isDevelopment(): boolean {
  return process.env.LINKURATOR_APP_ENV === 'development' || process.env.NODE_ENV === 'development';
}

// In development, derive the host from the browser's address bar (falling back to localhost
// for server-side rendering) so the app also works when opened via a LAN IP, e.g. from a phone.
function developmentHostname(): string {
  return typeof window !== 'undefined' ? window.location.hostname : 'localhost';
}

function webBaseUrl(): string {
  return isDevelopment() ? `http://${developmentHostname()}:3000` : 'https://www.linkurator.com';
}

function apiBaseUrl(): string {
  return isDevelopment() ? `http://${developmentHostname()}:9000` : 'https://api.linkurator.com';
}

function webUrl(path: string): string {
  return webBaseUrl() + path;
}

function apiUrl(path: string): string {
  return apiBaseUrl() + path;
}

const SUBSCRIPTIONS_PROVIDER_PARAM = "provider";

const webPaths = {
  landing: (): string => '/',
  home: (): string => '/home',
  login: (): string => '/login',
  forgotPassword: (): string => '/login/forgot-password',
  register: (): string => '/register',
  registerEmailSent: (): string => '/register/email-sent',
  registerValidate: (): string => '/register/validate',
  topics: (): string => '/topics',
  topic: (topicId: string): string => `/topics/${topicId}`,
  subscriptions: (): string => '/subscriptions',
  subscription: (subscriptionId: string): string => `/subscriptions/${subscriptionId}`,
  subscriptionsOfProvider: (provider: string): string =>
    `/subscriptions?${SUBSCRIPTIONS_PROVIDER_PARAM}=${encodeURIComponent(provider)}`,
  curators: (): string => '/curators',
  curator: (username: string): string => `/curators/${encodeURIComponent(username)}`,
  chats: (): string => '/chats',
  chat: (chatId: string): string => `/chats/${chatId}`,
  profile: (): string => '/profile',
  settings: (): string => '/settings',
  notifications: (): string => '/notifications',
  admin: (): string => '/admin',
  termsOfService: (): string => '/tos',
  privacyPolicy: (): string => '/privacy',
};

const apiPaths = {
  base: (): string => apiBaseUrl(),

  login: (): string => apiUrl(`/login/?redirect_uri=${encodeURI(webUrl(webPaths.home()))}`),
  logout: (): string => apiUrl(`/logout/?redirect_uri=${encodeURI(webUrl(webPaths.login()))}`),
  register: (): string => apiUrl(`/register/?redirect_uri=${encodeURI(webUrl(webPaths.home()))}`),
  loginEmail: (): string => apiUrl('/login_email'),
  loginMethods: (): string => apiUrl('/login_methods'),
  registerEmail: (): string => apiUrl('/register_email/'),
  validateEmail: (requestId: string): string => apiUrl(`/validate_email/${requestId}`),
  forgotPassword: (): string => apiUrl('/change_password/'),
  changePassword: (requestId: string): string => apiUrl(`/change_password/${requestId}`),

  profile: (): string => apiUrl('/profile/'),
  userFilters: (): string => apiUrl('/filters/'),
  providers: (): string => apiUrl('/providers/'),

  topics: (): string => apiUrl('/topics/'),
  topic: (topicId: string): string => apiUrl(`/topics/${topicId}`),
  topicsByName: (name: string): string => apiUrl(`/topics/name/${name}`),
  topicItems: (topicId: string): string => apiUrl(`/topics/${topicId}/items`),
  favoriteTopicsItems: (): string => apiUrl('/topics/favorites/items'),
  topicSubscription: (topicId: string, subscriptionId: string): string =>
    apiUrl(`/topics/${topicId}/subscriptions/${subscriptionId}`),
  topicFollow: (topicId: string): string => apiUrl(`/topics/${topicId}/follow`),
  topicFavorite: (topicId: string): string => apiUrl(`/topics/${topicId}/favorite`),

  subscriptions: (): string => apiUrl('/subscriptions/'),
  subscriptionsSearch: (): string => apiUrl('/subscriptions/search'),
  subscriptionsItems: (): string => apiUrl('/subscriptions/items'),
  subscriptionsImportOpml: (): string => apiUrl('/subscriptions/import/opml'),
  subscriptionsImportYoutube: (): string => apiUrl(
    `/subscriptions/sync/youtube?redirect_uri=${encodeURIComponent(webUrl(webPaths.subscriptionsOfProvider("youtube")))}`),
  subscriptionsImportPatreon: (): string => apiUrl(
    `/subscriptions/sync/patreon?redirect_uri=${encodeURIComponent(webUrl(webPaths.subscriptionsOfProvider("patreon")))}`),
  subscriptionsImportSpotify: (): string => apiUrl('/subscriptions/sync/spotify'),
  subscription: (subscriptionId: string): string => apiUrl(`/subscriptions/${subscriptionId}`),
  subscriptionItems: (subscriptionId: string): string => apiUrl(`/subscriptions/${subscriptionId}/items`),
  subscriptionRefresh: (subscriptionId: string): string => apiUrl(`/subscriptions/${subscriptionId}/refresh`),
  subscriptionFollow: (subscriptionId: string): string => apiUrl(`/subscriptions/${subscriptionId}/follow`),
  subscriptionDiscontinued: (subscriptionId: string): string => apiUrl(`/subscriptions/${subscriptionId}/discontinued`),

  item: (itemId: string): string => apiUrl(`/items/${itemId}`),
  itemInteraction: (itemId: string, interactionType: string): string =>
    apiUrl(`/items/${itemId}/interactions/${interactionType}`),

  curators: (): string => apiUrl('/curators/'),
  curatorByUsername: (username: string): string => apiUrl(`/curators/username/${username}`),
  curatorFollow: (curatorId: string): string => apiUrl(`/curators/${curatorId}/follow`),
  curatorTopics: (curatorId: string): string => apiUrl(`/curators/${curatorId}/topics`),
  curatorSubscriptions: (curatorId: string): string => apiUrl(`/curators/${curatorId}/subscriptions`),
  curatorSuggestions: (curatorId: string): string => apiUrl(`/curators/${curatorId}/suggestions`),
  curatorItems: (curatorId: string): string => apiUrl(`/curators/${curatorId}/items`),
  followedCuratorsItems: (): string => apiUrl('/curators/items'),

  chats: (): string => apiUrl('/chats'),
  chat: (chatId: string): string => apiUrl(`/chats/${chatId}`),
  chatMessages: (chatId: string): string => apiUrl(`/chats/${chatId}/messages`),

  notifications: (): string => apiUrl('/notifications/'),
  notificationsUnreadCount: (): string => apiUrl('/notifications/unread/count'),
  notificationsRead: (): string => apiUrl('/notifications/read'),

  adminStatistics: (): string => apiUrl('/admin/statistics'),
  adminUsers: (): string => apiUrl('/admin/users'),
  adminAdmins: (): string => apiUrl('/admin/admins'),
  adminAdmin: (userId: string): string => apiUrl(`/admin/admins/${userId}`),
};

export {webPaths, webUrl, apiPaths, SUBSCRIPTIONS_PROVIDER_PARAM};
