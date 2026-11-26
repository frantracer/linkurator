import React from "react";
import {useLocale} from "next-intl";

type StatTileProps = {
  label: string;
  value: number;
  caption?: string;
}

const StatTile = ({label, value, caption}: StatTileProps) => {
  const locale = useLocale();
  const compactFormat = new Intl.NumberFormat(locale, {notation: "compact", maximumFractionDigits: 1});
  const fullFormat = new Intl.NumberFormat(locale);

  return (
    <section className="flex flex-col gap-1 h-full min-w-0 p-4 rounded-2xl border border-neutral bg-base-100">
      <h3 className="text-sm font-medium text-base-content/70 truncate">{label}</h3>
      <p className="text-3xl font-semibold tabular-nums" title={fullFormat.format(value)}>
        {compactFormat.format(value)}
      </p>
      {caption && <p className="text-xs text-base-content/60">{caption}</p>}
    </section>
  );
}

export default StatTile;
