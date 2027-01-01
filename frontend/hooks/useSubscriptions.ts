import {useQuery, useQueryClient} from '@tanstack/react-query';
import {useCallback} from 'react';
import {Subscription, subscriptionSorting} from '../entities/Subscription';
import {getSubscriptions} from '../services/subscriptionService';
import {subscriptionQueryKeys} from './useSubscription';
import {Profile} from "../services/profileService";

type subscriptionState = {
  subscriptions: Subscription[];
  subscriptionsAreLoading: boolean;
  refreshSubscriptions: () => void;
  updateFollowStatus: (subscription: Subscription, followed: boolean) => void;
}

const useSubscriptions = (profile: Profile | null | undefined): subscriptionState => {
  const fetchSubscriptions = () => {
    if (profile) {
      return getSubscriptions().then(
        subscriptions => subscriptions.sort(subscriptionSorting)
      );
    } else {
      return Promise.resolve([]);
    }
  };

  const queryClient = useQueryClient();
  const {data: subscriptions = [], isLoading: subscriptionsAreLoading, refetch} = useQuery({
    queryKey: ['subscriptions'],
    queryFn: fetchSubscriptions,
    enabled: !!profile,
    staleTime: 60000,
  });

  const refreshSubscriptions = useCallback(() => {
    queryClient.invalidateQueries({queryKey: ['latestSubscriptionItems']});
    queryClient.invalidateQueries({queryKey: subscriptionQueryKeys.all});
    // Curator lists show whether the user follows each subscription
    queryClient.invalidateQueries({
      predicate: query => query.queryKey[0] === 'curator' &&
        (query.queryKey[2] === 'suggestions' || query.queryKey[2] === 'subscriptions'),
    });
    refetch();
  }, [queryClient, refetch]);

  const updateFollowStatus = (subscription: Subscription, followed: boolean) => {
    const updated = {...subscription, followed};
    // Unfollowing switches the page from the list to the individual subscription query.
    queryClient.setQueryData(subscriptionQueryKeys.byId(subscription.uuid), updated);
    queryClient.setQueryData<Subscription[]>(['subscriptions'], current => {
      if (!current) return current;
      const others = current.filter(item => item.uuid !== subscription.uuid);
      return followed ? [...others, updated].sort(subscriptionSorting) : others;
    });
    refreshSubscriptions();
  };

  return {
    subscriptions,
    subscriptionsAreLoading,
    refreshSubscriptions,
    updateFollowStatus,
  };
};

export default useSubscriptions;
