'use client';

import {useTranslations} from 'next-intl';
import EmptyStateBox from "../../../../../components/atoms/EmptyStateBox";
import {useRouter} from "next/navigation";
import React, {useEffect, useState} from "react";
import Button from "../../../../../components/atoms/Button";
import {
  ChatBubbleIcon,
  EllipsisHorizontalIcon,
  PencilIcon,
  PlayCircleIcon,
  RefreshIcon,
  ShareIcon,
  StopCircleIcon
} from "../../../../../components/atoms/Icons";
import useShareLink from "../../../../../hooks/useShareLink";
import Miniature from "../../../../../components/atoms/Miniature";
import PageHeader from "../../../../../components/organism/PageHeader";
import FollowToggleButton from "../../../../../components/molecules/FollowToggleButton";
import DiscontinuedBadge from "../../../../../components/molecules/DiscontinuedBadge";
import MenuAction from "../../../../../components/molecules/MenuAction";
import Avatar from "../../../../../components/atoms/Avatar";
import AssignTopicModal, {AssignTopicModalId} from "../../../../../components/organism/AssignTopicModal";
import FilterToggleButton from "../../../../../components/molecules/FilterToggleButton";
import useFilterBarVisibility from "../../../../../hooks/useFilterBarVisibility";
import ContentFilterBar from "../../../../../components/organism/ContentFilterBar";
import ContentItemCardGrid from "../../../../../components/organism/ContentItemCardGrid";
import {getProviderIcon, getProviderPrettyName} from "../../../../../entities/Provider";
import {Subscription} from "../../../../../entities/Subscription";
import useProviders from "../../../../../hooks/useProviders";
import useFilters from "../../../../../hooks/useFilters";
import useProfile from "../../../../../hooks/useProfile";
import useSubscription from "../../../../../hooks/useSubscription";
import useSubscriptionItems from "../../../../../hooks/useSubscriptionItems";
import useSubscriptions from "../../../../../hooks/useSubscriptions";
import {useTopics} from "../../../../../hooks/useTopics";
import {
  followSubscription,
  refreshSubscription,
  setSubscriptionDiscontinued,
  unfollowSubscription
} from "../../../../../services/subscriptionService";
import {openModal} from "../../../../../utilities/modalAction";
import {newScopedChatPath, scopeFromFilters} from "../../../../../utilities/chatScope";
import Dropdown from "../../../../../components/atoms/Dropdown";
import Menu from "../../../../../components/atoms/Menu";
import {useToast} from "../../../../../contexts/ToastContext";

const REFRESH_SUBSCRIPTIONS_INTERVAL = 10000;

const SubscriptionPageComponent = ({subscriptionId}: { subscriptionId: string }) => {
  const t = useTranslations("common");
  const router = useRouter();
  const {showToast, showErrorToast} = useToast();
  const {providers} = useProviders();

  const {filters, setFilters, resetFilters, isModified: areFiltersModified, savedFilters} = useFilters();
  const {showFilters, toggleFilters} = useFilterBarVisibility();
  const [debouncedFilters, setDebouncedFilters] = useState(filters);
  const {profile, profileIsLoading} = useProfile();
  const {subscriptions, refreshSubscriptions, updateFollowStatus} = useSubscriptions(profile);
  const {topics, refreshTopics} = useTopics(profile, profileIsLoading);
  const {
    subscription: selectedSubscription,
    isSubscriptionError
  } = useSubscription(subscriptionId, subscriptions);

  const subscriptionUrl = selectedSubscription ? selectedSubscription.url : "";
  const subscriptionName = selectedSubscription ? selectedSubscription.name : "";

  const isUserLogged = !!(profile)

  const {
    subscriptionsItems,
    refreshSubscriptionItem,
    fetchMoreItems,
    isLoading,
    isFinished
  } = useSubscriptionItems(selectedSubscription, debouncedFilters);

  const handleChatAboutThis = () => {
    if (!selectedSubscription) return;
    router.push(newScopedChatPath(scopeFromFilters(filters, {subscriptionIds: [selectedSubscription.uuid]})));
  }

  const handleAssignSubscription = () => {
    openModal(AssignTopicModalId);
  }

  const handleRefreshSubscription = (subscriptionId: string, subscriptionName: string) => {
    refreshSubscription(subscriptionId).then(() => {
      refreshSubscriptions();
      showToast(t("subscription_updated"), subscriptionName);
    });
  }

  const handleToggleDiscontinued = async (subscription: Subscription) => {
    const shouldBeDiscontinued = !subscription.isDiscontinued;
    try {
      await setSubscriptionDiscontinued(subscription.uuid, shouldBeDiscontinued);
    } catch {
      showErrorToast(t("subscription_discontinued_change_failed"), subscription.name);
      return;
    }
    refreshSubscriptions();
    const message = shouldBeDiscontinued ? "subscription_marked_as_discontinued" : "subscription_marked_as_active";
    showToast(t(message), subscription.name);
  }

  const handleFollowChange = async (subscription: Subscription, followed: boolean) => {
    const changeFollow = followed ? followSubscription : unfollowSubscription;
    if (await changeFollow(subscription.uuid)) {
      updateFollowStatus(subscription, followed);
    } else {
      showErrorToast(t("subscription_follow_change_failed"), subscription.name);
    }
  }

  useEffect(() => {
    const interval = setInterval(() => {
      if (selectedSubscription && selectedSubscription.isBeingScanned) {
        refreshSubscriptions();
      } else {
        clearInterval(interval);
      }
    }, REFRESH_SUBSCRIPTIONS_INTERVAL)
    return () => clearInterval(interval)
  }, [refreshSubscriptions, selectedSubscription]);

  useEffect(() => {
    if (filters.textSearch === debouncedFilters.textSearch) {
      setDebouncedFilters(filters)
    } else {
      const timer = setTimeout(() => {
        setDebouncedFilters(filters)
      }, 500)
      return () => clearTimeout(timer)
    }
  }, [debouncedFilters.textSearch, filters]);

  const shareSubscription = useShareLink(subscriptionName);

  return (
    <div className="flex flex-col w-full h-full min-h-0 overflow-hidden">
      {!profileIsLoading && selectedSubscription &&
          <PageHeader
              title={subscriptionName}
              titleBadge={selectedSubscription.isDiscontinued && <DiscontinuedBadge/>}
              media={<Avatar src={selectedSubscription.thumbnail} alt=""/>}
              subtitle={
                <a href={subscriptionUrl} target="_blank" rel="noopener noreferrer"
                   className="inline-flex flex-row items-center gap-1 hover:text-primary">
                  <Miniature src={getProviderIcon(providers, selectedSubscription.provider)} alt=""/>
                  {t("open_source_page", {provider: getProviderPrettyName(providers, selectedSubscription.provider)})}
                </a>
              }
              actions={<>
                <div className="hidden sm:contents">
                  <Button primary={false} clickAction={handleChatAboutThis} tooltip={t("chat_about_this")}>
                      <ChatBubbleIcon/>
                      {t("ask_ai")}
                  </Button>
                </div>
                <FollowToggleButton followed={selectedSubscription.followed} isLoggedIn={isUserLogged}
                                    iconOnlyOnMobile={true}
                                    onFollow={() => handleFollowChange(selectedSubscription, true)}
                                    onUnfollow={() => handleFollowChange(selectedSubscription, false)}/>
                <Dropdown label={t("more")} button={<EllipsisHorizontalIcon/>} width={"narrow"} position="end"
                          bottom={true} closeOnClickInside={true}>
                    <Menu>
                        <MenuAction icon={<ChatBubbleIcon/>} label={t("ask_ai")} onClick={handleChatAboutThis}
                                    mobileOnly={true}/>
                        <MenuAction icon={<ShareIcon/>} label={t("share")} onClick={shareSubscription}/>
                      {isUserLogged &&
                          <MenuAction icon={<PencilIcon/>} label={t("assign")} onClick={handleAssignSubscription}/>
                      }
                      {profile?.is_admin &&
                          <MenuAction icon={<RefreshIcon/>} label={t("refresh")}
                                      onClick={() => handleRefreshSubscription(selectedSubscription.uuid, selectedSubscription.name)}/>
                      }
                      {profile?.is_admin &&
                          <MenuAction icon={selectedSubscription.isDiscontinued ? <PlayCircleIcon/> : <StopCircleIcon/>}
                                      label={t(selectedSubscription.isDiscontinued ? "mark_as_active" : "mark_as_discontinued")}
                                      onClick={() => handleToggleDiscontinued(selectedSubscription)}/>
                      }
                    </Menu>
                </Dropdown>
              </>}
          />
      }
      {(profileIsLoading || !selectedSubscription) && !isSubscriptionError &&
          <div className="h-16 shrink-0 border-b border-neutral bg-base-100"/>}
      <div className="flex flex-col flex-1 min-h-0 bg-base-300 overflow-auto">
        {isSubscriptionError &&
            <EmptyStateBox title={t("subscription_not_exist")} message={t("not_found_message")}/>
        }
        {selectedSubscription &&
            <ContentItemCardGrid
                refreshItem={refreshSubscriptionItem}
                fetchMoreItems={fetchMoreItems}
                items={subscriptionsItems}
                providers={providers}
                filters={debouncedFilters}
                showInteractions={isUserLogged}
                isLoading={isLoading}
                isFinished={isFinished}
                isBeingScanned={selectedSubscription.isBeingScanned}
                scanningEntityName={selectedSubscription.name}
                withSubscription={false}
                topics={topics.filter(topic => topic.subscriptions_ids.includes(selectedSubscription.uuid))}
                stripLeading={<FilterToggleButton isOpen={showFilters} isModified={areFiltersModified}
                                                  onClick={toggleFilters}/>}
                filterBar={showFilters &&
                    <ContentFilterBar savedFilters={savedFilters} filters={filters}
                                      showInteractions={isUserLogged}
                                      setFilters={setFilters}
                                      resetFilters={resetFilters}/>
                }
            />
        }
        {selectedSubscription &&
            <AssignTopicModal topics={topics}
                              subscription={selectedSubscription}
                              refreshTopics={refreshTopics}/>
        }
      </div>
    </div>
  );
};

export default SubscriptionPageComponent;
