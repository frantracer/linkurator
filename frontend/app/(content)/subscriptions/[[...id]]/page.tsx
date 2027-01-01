import type {Metadata} from 'next';
import {notFound} from 'next/navigation';
import {getSubscription} from '../../../../services/subscriptionService';
import SubscriptionPageComponent from './components/SubscriptionPage';
import SubscriptionsListPageComponent from './components/SubscriptionsListPage';

type SubscriptionPageParams = {
  params: Promise<{ id?: string[] }>
};

async function getSubscriptionId(params: SubscriptionPageParams['params']): Promise<string | undefined> {
  const {id} = await params;
  if (id && id.length > 1) notFound();
  return id?.[0];
}

export async function generateMetadata(
  {params}: SubscriptionPageParams,
): Promise<Metadata> {
  const id = await getSubscriptionId(params);
  const defaultTitle = 'Linkurator';
  let title = defaultTitle;

  if (id) {
    const subscription = await getSubscription(id)
    title = subscription ? subscription.name : defaultTitle;
  }

  return {
    title: title,
  }
}

export default async function SubscriptionPage({params}: SubscriptionPageParams) {
  const id = await getSubscriptionId(params);
  if (!id) {
    return <SubscriptionsListPageComponent/>
  }
  return <SubscriptionPageComponent subscriptionId={id}/>
}
