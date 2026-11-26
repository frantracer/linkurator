import React from "react";
import {useLocale, useTranslations} from "next-intl";
import useAdminStatistics from "../../../../hooks/useAdminStatistics";
import useProviders from "../../../../hooks/useProviders";
import {AdminStatistics} from "../../../../entities/Admin";
import {getProviderIcon, getProviderPrettyName} from "../../../../entities/Provider";
import StatTile from "../../../../components/molecules/StatTile";

const PERCENT = 100;

type ProviderRow = {
  providerName: string;
  subscriptions: number;
  items: number;
}

const toProviderRows = (statistics: AdminStatistics): ProviderRow[] => {
  const providerNames = new Set([
    ...Array.from(statistics.subscriptions.perProvider.keys()),
    ...Array.from(statistics.items.perProvider.keys()),
  ]);
  return Array.from(providerNames)
    .map(providerName => ({
      providerName,
      subscriptions: statistics.subscriptions.perProvider.get(providerName) ?? 0,
      items: statistics.items.perProvider.get(providerName) ?? 0,
    }))
    .sort((first, second) => second.items - first.items);
}

const AdminStatisticsSection = () => {
  const t = useTranslations("common");
  const locale = useLocale();
  const {statistics, statisticsAreLoading, statisticsHaveFailed} = useAdminStatistics();
  const {providers} = useProviders();
  const fullFormat = new Intl.NumberFormat(locale);

  if (statisticsAreLoading) {
    return (
      <div className="flex flex-col gap-3" aria-busy="true">
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
          {[0, 1, 2, 3].map(index => <div key={index} className="h-24 rounded-2xl bg-base-100 animate-pulse"/>)}
        </div>
        <div className="h-48 rounded-2xl bg-base-100 animate-pulse"/>
      </div>
    );
  }

  if (statisticsHaveFailed || !statistics) {
    return <p role="alert" className="text-sm text-error">{t("error_loading_statistics")}</p>;
  }

  const activePercentage = statistics.registeredUsers === 0
    ? 0
    : Math.round(statistics.activeUsers / statistics.registeredUsers * PERCENT);
  const providerRows = toProviderRows(statistics);

  return (
    <section className="flex flex-col gap-3" aria-labelledby="admin-statistics-title">
      <h2 id="admin-statistics-title" className="text-base font-semibold">{t("statistics")}</h2>
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 items-stretch">
        <StatTile label={t("registered_users")} value={statistics.registeredUsers}/>
        <StatTile
          label={t("active_users")}
          value={statistics.activeUsers}
          caption={t("active_users_caption", {percentage: activePercentage})}
        />
        <StatTile label={t("subscriptions")} value={statistics.subscriptions.total}/>
        <StatTile label={t("items")} value={statistics.items.total}/>
      </div>
      {providerRows.length > 0 && (
        <div className="rounded-2xl border border-neutral bg-base-100 overflow-x-auto">
          <table className="table table-sm">
            <caption className="px-4 pt-4 pb-2 text-left text-sm font-semibold">{t("by_provider")}</caption>
            <thead>
              <tr className="border-neutral">
                <th scope="col" className="pl-4">{t("provider")}</th>
                <th scope="col" className="text-right">{t("subscriptions")}</th>
                <th scope="col" className="text-right pr-4">{t("items")}</th>
              </tr>
            </thead>
            <tbody>
              {providerRows.map(row => {
                const iconUrl = getProviderIcon(providers, row.providerName);
                return (
                  <tr key={row.providerName} className="border-neutral">
                    <th scope="row" className="pl-4 font-normal">
                      <span className="flex flex-row items-center gap-2">
                        {iconUrl && <img src={iconUrl} alt="" className="w-4 h-4 rounded-sm object-contain"/>}
                        {getProviderPrettyName(providers, row.providerName)}
                      </span>
                    </th>
                    <td className="text-right tabular-nums">{fullFormat.format(row.subscriptions)}</td>
                    <td className="text-right tabular-nums pr-4">{fullFormat.format(row.items)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

export default AdminStatisticsSection;
