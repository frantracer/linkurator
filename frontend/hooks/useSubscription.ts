import {useQuery} from '@tanstack/react-query';
import {Subscription} from '../entities/Subscription';
import {getSubscription} from '../services/subscriptionService';

export const subscriptionQueryKeys = {
  all: ['subscription'],
  byId: (subscriptionId: string | undefined) => ['subscription', subscriptionId],
};

type subscriptionState = {
  subscription: Subscription | null;
  isSubscriptionLoading: boolean;
  isSubscriptionError: boolean;
}

const useSubscription = (subscriptionId: string | undefined, subscriptions: Subscription[]): subscriptionState => {
  const followedSubscription = subscriptions.find(subscription => subscription.uuid === subscriptionId);
  const {data, isLoading, isError} = useQuery({
    queryKey: subscriptionQueryKeys.byId(subscriptionId),
    enabled: !!subscriptionId && !followedSubscription,
    queryFn: async () => {
      if (!subscriptionId) return null;
      const subscription = await getSubscription(subscriptionId);
      if (!subscription) throw new Error("Subscription not found");
      return subscription;
    },
    retry: false,
  });

  return {
    subscription: followedSubscription ?? data ?? null,
    isSubscriptionLoading: !followedSubscription && isLoading,
    isSubscriptionError: !followedSubscription && !data && isError,
  };
};

export default useSubscription;
