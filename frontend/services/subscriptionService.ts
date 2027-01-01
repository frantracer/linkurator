import {apiPaths, webPaths, webUrl} from "../configuration";
import axios from "axios";
import {isBeingScanned, Subscription} from "../entities/Subscription";
import {SubscriptionItem} from "../entities/SubscriptionItem";
import {replaceBaseUrl} from "../utilities/replaceBaseUrl";
import {ITEMS_PER_PAGE} from "../utilities/constants";
import {InteractionFilter} from "./common";

export type SubscriptionResponse = {
  elements: Subscription[];
}

export type SubscriptionItemsResponse = {
  elements: SubscriptionItem[];
  nextPage: URL | undefined;
}

export type SubscriptionJson = {
  uuid: string;
  name: string;
  url: string;
  thumbnail: string;
  provider: string;
  scanned_at: string;
  followed: boolean;
  is_discontinued: boolean;
}

export type SubscriptionListJson = {
  elements: SubscriptionJson[];
}

type RecommendedByJson = {
  curator: {
    id: string;
    username: string;
    avatar_url: string;
    followed: boolean;
  };
  created_at: string;
}

export type SubscriptionItemJson = {
  uuid: string;
  name: string;
  url: string;
  thumbnail: string;
  published_at: string;
  subscription_uuid: string;
  subscription: SubscriptionJson;
  recommended: boolean;
  discouraged: boolean;
  viewed: boolean;
  hidden: boolean;
  duration: number | null;
  recommended_by: RecommendedByJson[];
}

export type SubscriptionItemListJson = {
  elements: SubscriptionItemJson[];
  next_page: string | null;
}

export const mapJsonToSubscription = (json: SubscriptionJson): Subscription => ({
  uuid: json.uuid,
  name: json.name,
  url: json.url,
  thumbnail: json.thumbnail,
  provider: json.provider,
  followed: json.followed,
  // Discontinued subscriptions are not scanned automatically, so the page would wait for the scan forever
  isBeingScanned: isBeingScanned(json.scanned_at) && !json.is_discontinued,
  isDiscontinued: json.is_discontinued,
});

export const mapJsonItemToSubscriptionItem = (json: SubscriptionItemJson): SubscriptionItem => {
  const published_at = new Date(json.published_at);
  if (isNaN(published_at.getTime())) {
    throw new Error("Published at is not a valid date");
  }
  return {
    uuid: json.uuid,
    name: json.name,
    url: json.url,
    thumbnail: json.thumbnail,
    published_at: published_at,
    subscription_uuid: json.subscription_uuid,
    subscription: mapJsonToSubscription(json.subscription),
    recommended: json.recommended,
    discouraged: json.discouraged,
    viewed: json.viewed,
    hidden: json.hidden,
    duration: json.duration ?? undefined,
    recommended_by: json.recommended_by.map((r) => ({
      curator: {
        id: r.curator.id,
        username: r.curator.username,
        avatar_url: r.curator.avatar_url,
        followed: r.curator.followed,
      },
      created_at: new Date(r.created_at),
    })),
  };
}

export const mapJsonToSubscriptionItemsResponse = (json: SubscriptionItemListJson): SubscriptionItemsResponse => {
  return {
    elements: json.elements.map(mapJsonItemToSubscriptionItem),
    nextPage: json.next_page ? replaceBaseUrl(new URL(json.next_page), new URL(apiPaths.base())) : undefined,
  };
}

const mapJsonToSubscriptionResponse = (json: SubscriptionListJson): SubscriptionResponse => {
  return {
    elements: json.elements.map(mapJsonToSubscription),
  };
}

export async function getSubscriptions(): Promise<Subscription[]> {
  let subscriptions: Subscription[] = []
  const {data, status} = await axios.get<SubscriptionListJson>(apiPaths.subscriptions(), {withCredentials: true});
  if (status === 200) {
    const response = mapJsonToSubscriptionResponse(data);
    subscriptions = response.elements;
  } else {
    console.error("Error retrieving subscriptions", data);
  }
  return subscriptions
}

export async function getSubscriptionsByNameOrUrl(nameOrUrl: string, provider?: string): Promise<Subscription[]> {
  let subscriptions: Subscription[] = []
  let url = apiPaths.subscriptionsSearch() + "?name_or_url=" + nameOrUrl;
  if (provider) {
    url += "&provider=" + provider;
  }
  const {data, status} = await axios.get<SubscriptionListJson>(url, {withCredentials: true});
  if (status === 200) {
    const response = mapJsonToSubscriptionResponse(data);
    subscriptions = response.elements;
  } else {
    console.error("Error retrieving subscriptions", data);
  }
  return subscriptions
}

export async function getSubscription(uuid: string): Promise<Subscription | undefined> {
  try {
    const url = apiPaths.subscription(uuid);
    const response = await axios.get<SubscriptionJson>(url, {withCredentials: true});
    if (response.status === 200) {
      return mapJsonToSubscription(response.data);
    }
  } catch (error: any) {
    console.error("Error retrieving subscription", error);
  }
  return undefined;
}

export async function getSubscriptionItems(
  uuid: string,
  minDuration: number | undefined,
  maxDuration: number | undefined,
  searchText: string = "",
  interactionsToInclude: InteractionFilter[] = []
): Promise<SubscriptionItemsResponse> {
  let items: SubscriptionItem[] = []
  let nextPage: URL | undefined = undefined;
  try {
    const searchParam = searchText ? "&search=" + searchText : "";
    const interactionsParam = interactionsToInclude.length > 0 ? "&include_interactions=" + interactionsToInclude.join(",") : "";
    const minDurationParam = minDuration !== undefined ? "&min_duration=" + minDuration : "";
    const maxDurationParam = maxDuration !== undefined ? "&max_duration=" + maxDuration : "";
    const url = apiPaths.subscriptionItems(uuid) + "?page_size=" + ITEMS_PER_PAGE + searchParam +
      interactionsParam + minDurationParam + maxDurationParam;
    const {status, data} = await axios.get<SubscriptionItemListJson>(url, {withCredentials: true});
    if (status === 200) {
      const response = mapJsonToSubscriptionItemsResponse(data);
      items = response.elements;
      nextPage = response.nextPage ? new URL(response.nextPage) : undefined;
    }
  } catch (error: any) {
    console.error("Error retrieving topic items", error);
  }
  return {elements: items, nextPage: nextPage};
}

export async function getSubscriptionItemsFromUrl(url: URL): Promise<SubscriptionItemsResponse> {
  let items: SubscriptionItem[] = []
  let nextPage: URL | undefined = undefined;
  try {
    const {status, data} = await axios.get<SubscriptionItemListJson>(url.toString(), {withCredentials: true});
    if (status === 200) {
      const response = mapJsonToSubscriptionItemsResponse(data);
      items = response.elements;
      nextPage = response.nextPage ? new URL(response.nextPage) : undefined;
    }
  } catch (error: any) {
    console.error("Error retrieving topic items from url", error);
  }
  return {elements: items, nextPage: nextPage};
}

export async function getItem(uuid: string): Promise<SubscriptionItem | undefined> {
  try {
    const url = apiPaths.item(uuid);
    const response = await axios.get<SubscriptionItemJson>(url, {withCredentials: true});
    if (response.status === 200) {
      return mapJsonItemToSubscriptionItem(response.data);
    }
  } catch (error: any) {
    console.error("Error retrieving topic items", error);
  }
  return undefined;
}

export type ImportOpmlResult = {
  imported: number;
  alreadyFollowed: number;
  failed: number;
  topicsCreated: number;
}

export async function importOpmlSubscriptions(file: File, createTopics: boolean): Promise<ImportOpmlResult | undefined> {
  try {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("create_topics", String(createTopics));
    const {data, status} = await axios.post(
      apiPaths.subscriptionsImportOpml(),
      formData,
      {withCredentials: true});
    if (status === 200) {
      return {
        imported: data.imported,
        alreadyFollowed: data.already_followed,
        failed: data.failed,
        topicsCreated: data.topics_created,
      };
    }
  } catch (error: any) {
    console.error("Error importing OPML subscriptions", error);
  }
  return undefined;
}

export type SpotifyImportRequestResult =
  | { status: "authorize"; authorizationUrl: string }
  | { status: "unavailable" }
  | { status: "error" };

type SpotifyImportAuthorizationResponse = {
  authorization_url: string;
}

export async function requestSpotifyImport(name: string, email: string): Promise<SpotifyImportRequestResult> {
  try {
    const {data} = await axios.post<SpotifyImportAuthorizationResponse>(
      apiPaths.subscriptionsImportSpotify(),
      {name: name, email: email, redirect_uri: webUrl(webPaths.subscriptionsOfProvider("spotify"))},
      {withCredentials: true});
    return {status: "authorize", authorizationUrl: data.authorization_url};
  } catch (error: unknown) {
    if (axios.isAxiosError(error) && error.response?.status === 503) {
      return {status: "unavailable"};
    }
    console.error("Error requesting the Spotify import", error);
  }
  return {status: "error"};
}

export async function refreshSubscription(uuid: string): Promise<boolean> {
  try {
    const url = apiPaths.subscriptionRefresh(uuid);
    const response = await axios.post(url, {}, {withCredentials: true});
    if (response.status === 200) {
      return true;
    }
  } catch (error: any) {
    console.error("Error refreshing subscription", error);
  }
  return false;
}

export async function setSubscriptionDiscontinued(uuid: string, isDiscontinued: boolean): Promise<void> {
  const url = apiPaths.subscriptionDiscontinued(uuid);
  if (isDiscontinued) {
    await axios.post(url, {}, {withCredentials: true});
  } else {
    await axios.delete(url, {withCredentials: true});
  }
}

export async function followSubscription(uuid: string): Promise<boolean> {
  try {
    const url = apiPaths.subscriptionFollow(uuid);
    const response = await axios.post(url, {}, {withCredentials: true});
    if (response.status === 201) {
      return true;
    }
  } catch (error: any) {
    console.error("Error following subscription", error);
  }
  return false;
}

export async function unfollowSubscription(uuid: string): Promise<boolean> {
  try {
    const url = apiPaths.subscriptionFollow(uuid);
    const response = await axios.delete(url, {withCredentials: true});
    if (response.status === 204) {
      return true;
    }
  } catch (error: any) {
    console.error("Error unfollowing subscription", error);
  }
  return false;
}

export async function getFollowedSubscriptionsItems(
  minDuration: number | undefined,
  maxDuration: number | undefined,
  searchText: string = "",
  interactionsToInclude: InteractionFilter[] = [],
  pageSize: number = ITEMS_PER_PAGE
): Promise<SubscriptionItemsResponse> {
  let items: SubscriptionItem[] = []
  let nextPage: URL | undefined = undefined;
  try {
    const searchParam = searchText ? "&search=" + searchText : "";
    const interactionsParam = interactionsToInclude.length > 0 ? "&include_interactions=" + interactionsToInclude.join(",") : "";
    const minDurationParam = minDuration !== undefined ? "&min_duration=" + minDuration : "";
    const maxDurationParam = maxDuration !== undefined ? "&max_duration=" + maxDuration : "";
    const url = apiPaths.subscriptionsItems() + "?page_size=" + pageSize + searchParam +
      interactionsParam + minDurationParam + maxDurationParam;
    const {status, data} = await axios.get<SubscriptionItemListJson>(url, {withCredentials: true});
    if (status === 200) {
      const response = mapJsonToSubscriptionItemsResponse(data);
      items = response.elements;
      nextPage = response.nextPage ? new URL(response.nextPage) : undefined;
    }
  } catch (error: any) {
    console.error("Error retrieving followed subscriptions items", error);
  }
  return {elements: items, nextPage: nextPage};
}
