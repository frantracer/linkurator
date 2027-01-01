import {Curator} from "../entities/Curators";
import axios from "axios";
import {apiPaths} from "../configuration";
import {Topic} from "../entities/Topic";
import {SubscriptionItem} from "../entities/SubscriptionItem";
import {Subscription} from "../entities/Subscription";
import {
  mapJsonToSubscription,
  mapJsonToSubscriptionItemsResponse,
  SubscriptionItemListJson,
  SubscriptionJson,
  SubscriptionListJson
} from "./subscriptionService";
import {InteractionFilter} from "./common";
import {CuratorSuggestions, emptyCuratorSuggestions} from "../entities/CuratorSuggestions";
import {mapJsonToTopic, TopicJson} from "./topicService";

type TopicSuggestionJson = {
  topic: TopicJson;
  shared_subscription_ids: string[];
  candidate_subscription_ids: string[];
  matching_user_topic_id: string | null;
}

type CuratorSuggestionsJson = {
  common_subscription_ids: string[];
  topics: TopicSuggestionJson[];
  subscriptions: SubscriptionJson[];
}

export type CuratorItemsResponse = {
  elements: SubscriptionItem[];
  nextPage: URL | undefined;
}

export async function getCurator(username: string | null): Promise<Curator | null> {
  if (username === null || username === "") {
    return null;
  }

  try {
    const {
      data,
      status
    } = await axios.get<Curator>(apiPaths.curatorByUsername(username), {withCredentials: true});

    if (status === 200) {
      return data
    } else {
      console.error("Error retrieving curator", data);
      return null;
    }
  } catch (error) {
    console.error("Error retrieving curator", error);
    return null;
  }
}

export async function getCurators(): Promise<Curator[]> {
  const {
    data,
    status
  } = await axios.get<Curator[]>(apiPaths.curators(), {withCredentials: true});
  if (status === 200) {
    return data
  } else {
    console.error("Error retrieving curators", data);
    return [];
  }
}

export async function searchCurators(username: string): Promise<Curator[]> {
  if (!username.trim()) {
    return [];
  }

  const {
    data,
    status
  } = await axios.get<Curator[]>(`${apiPaths.curators()}?username=${encodeURIComponent(username)}&mine=false`, {withCredentials: true});
  if (status === 200) {
    return data
  } else {
    console.error("Error searching curators", data);
    return [];
  }
}

export async function followCurator(curatorId: string): Promise<void> {
  const {
    status
  } = await axios.post(apiPaths.curatorFollow(curatorId), {}, {withCredentials: true});
  if (status !== 201) {
    console.error("Error following curator", status);
  }
}

export async function unfollowCurator(curatorId: string): Promise<void> {
  const {
    status
  } = await axios.delete(apiPaths.curatorFollow(curatorId), {withCredentials: true});
  if (status !== 204) {
    console.error("Error unfollowing curator", status);
  }
}

export async function getCuratorTopics(curatorId: string | null): Promise<Topic[]> {
  if (curatorId === null) {
    return [];
  }

  const {
    data,
    status
  } = await axios.get<Topic[]>(apiPaths.curatorTopics(curatorId), {withCredentials: true});
  if (status === 200) {
    return data
  } else {
    console.error("Error retrieving curator topics", data);
    return [];
  }
}

export async function getCuratorSubscriptions(curatorId: string | null): Promise<Subscription[]> {
  if (curatorId === null) {
    return [];
  }

  const {
    data,
    status
  } = await axios.get<SubscriptionListJson>(apiPaths.curatorSubscriptions(curatorId), {withCredentials: true});
  if (status === 200) {
    return data.elements.map(mapJsonToSubscription);
  } else {
    console.error("Error retrieving curator subscriptions", data);
    return [];
  }
}

export async function getCuratorSuggestions(curatorId: string | null): Promise<CuratorSuggestions> {
  if (curatorId === null) {
    return emptyCuratorSuggestions;
  }

  const {
    data,
    status
  } = await axios.get<CuratorSuggestionsJson>(apiPaths.curatorSuggestions(curatorId), {withCredentials: true});
  if (status !== 200) {
    throw new Error("Error retrieving curator suggestions");
  }

  return {
    commonSubscriptionIds: data.common_subscription_ids,
    topics: data.topics.map((suggestion) => ({
      topic: mapJsonToTopic(suggestion.topic),
      sharedSubscriptionIds: suggestion.shared_subscription_ids,
      candidateSubscriptionIds: suggestion.candidate_subscription_ids,
      matchingUserTopicId: suggestion.matching_user_topic_id,
    })),
    subscriptions: data.subscriptions.map(mapJsonToSubscription),
  };
}

export async function getCuratorItems(
  curatorId: string | null,
  minDuration: number | undefined,
  maxDuration: number | undefined,
  searchText: string = "",
  interactionsToInclude: InteractionFilter[] = [],
  includedSubscriptions: string[] | undefined = undefined,
): Promise<CuratorItemsResponse> {
  if (curatorId === null) {
    return {elements: [], nextPage: undefined};
  }
  const searchParam = searchText ? "&search=" + searchText : "";
  const minDurationParam = minDuration !== undefined ? "&min_duration=" + minDuration : "";
  const maxDurationParam = maxDuration !== undefined ? "&max_duration=" + maxDuration : "";
  const interactionsParam = interactionsToInclude.length > 0 ? "&include_interactions=" + interactionsToInclude.join(",") : "";
  const includedSubscriptionsParam = includedSubscriptions !== undefined ? "&included_subscriptions=" + includedSubscriptions.join(",") : "";
  const url = apiPaths.curatorItems(curatorId) + "?" + searchParam + minDurationParam + maxDurationParam +
    interactionsParam + includedSubscriptionsParam;

  const {
    data,
    status
  } = await axios.get<SubscriptionItemListJson>(url, {withCredentials: true});

  if (status === 200) {
    const response = mapJsonToSubscriptionItemsResponse(data);
    return {elements: response.elements, nextPage: response.nextPage};
  } else {
    console.error("Error retrieving curator items", data);
    return {elements: [], nextPage: undefined};
  }
}

export async function getFollowedCuratorsItems(
  minDuration: number | undefined,
  maxDuration: number | undefined,
  searchText: string = "",
  pageSize: number = 10
): Promise<CuratorItemsResponse> {
  const searchParam = searchText ? "&search=" + searchText : "";
  const minDurationParam = minDuration !== undefined ? "&min_duration=" + minDuration : "";
  const maxDurationParam = maxDuration !== undefined ? "&max_duration=" + maxDuration : "";
  const pageSizeParam = "&page_size=" + pageSize;
  const url = apiPaths.followedCuratorsItems() + "?" + searchParam + minDurationParam + maxDurationParam + pageSizeParam;

  try {
    const {data, status} = await axios.get<SubscriptionItemListJson>(url, {withCredentials: true});
    if (status === 200) {
      return mapJsonToSubscriptionItemsResponse(data);
    }
    console.error("Error retrieving followed curators items", data);
  } catch (error) {
    console.error("Error retrieving followed curators items", error);
  }
  return {elements: [], nextPage: undefined};
}

export async function getCuratorItemsFromUrl(url: URL): Promise<CuratorItemsResponse> {
  const {
    data,
    status
  } = await axios.get<SubscriptionItemListJson>(url.toString(), {withCredentials: true});
  if (status === 200) {
    const response = mapJsonToSubscriptionItemsResponse(data);
    return {elements: response.elements, nextPage: response.nextPage};
  } else {
    console.error("Error retrieving curator items", data);
    return {elements: [], nextPage: undefined};
  }
}
