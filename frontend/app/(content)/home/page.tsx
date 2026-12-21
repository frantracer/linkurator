'use client';

import {useTranslations} from "next-intl";
import {useRouter, useSearchParams} from "next/navigation";
import React, {Suspense, useEffect, useState} from "react";
import PageHeader from "../../../components/organism/PageHeader";
import {webPaths} from "../../../configuration";
import useProfile from "../../../hooks/useProfile";
import useSubscriptions from "../../../hooks/useSubscriptions";
import {useTopics} from "../../../hooks/useTopics";
import useFilters from "../../../hooks/useFilters";
import useLatestSubscriptionItems from "../../../hooks/useLatestSubscriptionItems";
import useLatestFavoriteTopicItems from "../../../hooks/useLatestFavoriteTopicItems";
import useLatestFollowedCuratorItems from "../../../hooks/useLatestFollowedCuratorItems";
import {useCurators} from "../../../hooks/useCurators";
import useProviders from "../../../hooks/useProviders";
import {
  CuratorIcon,
  HomeIcon,
  StarIcon,
  SubscriptionIcon
} from "../../../components/atoms/Icons";
import Tag from "../../../components/atoms/Tag";
import TagsRow from "../../../components/atoms/TagsRow";
import ContentItemCardGrid, {ContentItemCardGridSkeleton} from "../../../components/organism/ContentItemCardGrid";
import FilterToggleButton from "../../../components/molecules/FilterToggleButton";
import useFilterBarVisibility from "../../../hooks/useFilterBarVisibility";
import ContentFilterBar from "../../../components/organism/ContentFilterBar";
import EmptyStateNoFavoriteTopics from "../../../components/organism/EmptyStateNoFavoriteTopics";
import EmptyStateNoFollowedCurators from "../../../components/organism/EmptyStateNoFollowedCurators";
import EmptyStateNoMatches from "../../../components/organism/EmptyStateNoMatches";
import EmptyStateOrganizeSubscriptions from "../../../components/organism/EmptyStateOrganizeSubscriptions";
import EmptyStateImportSubscriptions from "../../../components/organism/EmptyStateImportSubscriptions";
import {SubscriptionItem} from "../../../entities/SubscriptionItem";

type SectionKey = "curators" | "favorites" | "subscriptions";

const SECTION_KEYS: SectionKey[] = ["curators", "favorites", "subscriptions"];
const DEFAULT_SECTION: SectionKey = "favorites";

const HomePageComponent = () => {
  const t = useTranslations("common");
  const router = useRouter();
  const searchParams = useSearchParams();
  const {providers} = useProviders();

  const [selectedSection, setSelectedSection] = useState<SectionKey>(DEFAULT_SECTION);

  const sectionParam = searchParams.get("section");

  useEffect(() => {
    const nextSection = sectionParam && SECTION_KEYS.includes(sectionParam as SectionKey)
      ? sectionParam as SectionKey
      : DEFAULT_SECTION;
    setSelectedSection(nextSection);
  }, [sectionParam]);

  const selectSection = (key: SectionKey) => {
    if (key === selectedSection) {
      return;
    }
    router.push(`${webPaths.home()}?section=${key}`);
  };

  const {profile, profileIsLoading} = useProfile();
  const {subscriptions, subscriptionsAreLoading} = useSubscriptions(profile);
  const {topics, topicsAreLoading} = useTopics(profile, profileIsLoading);
  const {filters, setFilters, resetFilters, isModified: areFiltersModified, savedFilters} = useFilters();
  const {showFilters, toggleFilters} = useFilterBarVisibility();
  const [debouncedFilters, setDebouncedFilters] = useState(filters);
  const {
    latestItems,
    isLoading: latestItemsLoading,
    isFinished: latestItemsFinished,
    refetch: refetchSubscriptionItems,
    fetchMoreItems: fetchMoreSubscriptionItems
  } = useLatestSubscriptionItems(subscriptions, 20, debouncedFilters);
  const {
    latestFavoriteItems,
    isLoading: latestFavoriteItemsLoading,
    isFinished: latestFavoriteItemsFinished,
    refetch: refetchFavoriteTopicItems,
    fetchMoreItems: fetchMoreFavoriteTopicItems
  } = useLatestFavoriteTopicItems(topics, debouncedFilters);
  const {curators} = useCurators(profile, profileIsLoading);
  const {
    latestCuratorItems,
    isLoading: latestCuratorItemsLoading,
    isFinished: latestCuratorItemsFinished,
    refetch: refetchCuratorItems,
    fetchMoreItems: fetchMoreCuratorItems
  } = useLatestFollowedCuratorItems(20, debouncedFilters);

  const isLoading = profileIsLoading || subscriptionsAreLoading || topicsAreLoading;
  const hasSubscriptions = subscriptions.length > 0;
  const hasTopics = topics.length > 0;
  const hasFavoriteTopics = topics.some(topic => topic.is_favorite);
  const noMatches = <EmptyStateNoMatches onClearFilters={areFiltersModified ? resetFilters : undefined}/>;
  const hasFollowedCurators = curators.length > 0;

  const sections: {
    key: SectionKey;
    title: string;
    icon: React.ReactNode;
    items: SubscriptionItem[];
    isLoading: boolean;
    isFinished: boolean;
    refetch: () => void;
    fetchMoreItems: () => void;
    emptyState: React.ReactNode;
  }[] = [
    {
      key: "favorites",
      title: t("favorites"),
      icon: <StarIcon/>,
      items: latestFavoriteItems,
      isLoading: latestFavoriteItemsLoading,
      isFinished: latestFavoriteItemsFinished,
      refetch: refetchFavoriteTopicItems,
      fetchMoreItems: fetchMoreFavoriteTopicItems,
      emptyState: !hasSubscriptions
        ? <EmptyStateImportSubscriptions/>
        : !hasTopics
          ? <EmptyStateOrganizeSubscriptions/>
          : !hasFavoriteTopics
            ? <EmptyStateNoFavoriteTopics/>
            : noMatches,
    },
    {
      key: "curators",
      title: t("curators"),
      icon: <CuratorIcon/>,
      items: latestCuratorItems,
      isLoading: latestCuratorItemsLoading,
      isFinished: latestCuratorItemsFinished,
      refetch: refetchCuratorItems,
      fetchMoreItems: fetchMoreCuratorItems,
      emptyState: hasFollowedCurators ? noMatches : <EmptyStateNoFollowedCurators/>,
    },
    {
      key: "subscriptions",
      title: t("subscriptions"),
      icon: <SubscriptionIcon/>,
      items: latestItems,
      isLoading: latestItemsLoading,
      isFinished: latestItemsFinished,
      refetch: refetchSubscriptionItems,
      fetchMoreItems: fetchMoreSubscriptionItems,
      emptyState: hasSubscriptions
        ? noMatches
        : <EmptyStateImportSubscriptions/>,
    },
  ];

  const activeSection = sections.find(section => section.key === selectedSection) ?? sections[0];
  const showEmptyState = !activeSection.isLoading && activeSection.items.length === 0;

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

  useEffect(() => {
    if (!profileIsLoading && !profile) {
      router.push(webPaths.login());
    }
  }, [router, profile, profileIsLoading]);

  if (!profile) {
    return null;
  }

  return (
    <div className="flex flex-col w-full h-full min-h-0 overflow-hidden bg-base-300">
      <PageHeader title={t("home")} icon={<HomeIcon/>} showNotifications={true}/>

      {isLoading && <ContentItemCardGridSkeleton/>}

      {!isLoading &&
          <>
              <TagsRow leading={<FilterToggleButton isOpen={showFilters} isModified={areFiltersModified}
                                                    onClick={toggleFilters}/>}>
                {sections.map(section => (
                  <Tag
                    key={section.key}
                    selected={section.key === selectedSection}
                    onClick={() => selectSection(section.key)}
                  >
                    <div className="flex flex-row items-center gap-1 whitespace-nowrap">
                      {section.icon}
                      {section.title}
                    </div>
                  </Tag>
                ))}
              </TagsRow>
              {showFilters && <ContentFilterBar savedFilters={savedFilters} filters={filters}
                                showInteractions={true}
                                setFilters={setFilters}
                                resetFilters={resetFilters}/>}

            {showEmptyState
              ? <div className="flex-1 overflow-y-auto p-4 flex items-center justify-center pb-mobile-nav">
                {activeSection.emptyState}
              </div>
              : <div className="flex-1 min-h-0">
                <ContentItemCardGrid
                  items={activeSection.items}
                  providers={providers}
                  fetchMoreItems={activeSection.fetchMoreItems}
                  refreshItem={() => activeSection.refetch()}
                  filters={debouncedFilters}
                  isLoading={activeSection.isLoading}
                  isFinished={activeSection.isFinished}
                  showInteractions={true}
                />
              </div>
            }
          </>
      }
    </div>
  );
};

const HomePage = () => (
  <Suspense>
    <HomePageComponent/>
  </Suspense>
);

export default HomePage;
