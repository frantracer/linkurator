import React from "react";
import {useTranslations} from "next-intl";
import {StopCircleIcon} from "../atoms/Icons";

const DiscontinuedBadge = () => {
  const t = useTranslations("common");

  return (
    <span title={t("subscription_discontinued_notice")}
          className="badge badge-ghost shrink-0 gap-1 text-xs [&>svg]:size-4">
      <StopCircleIcon/>
      <span className="[@container(max-width:15rem)]:sr-only">{t("discontinued")}</span>
    </span>
  );
}

export default DiscontinuedBadge;
