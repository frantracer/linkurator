import React from "react";
import {useTranslations} from "next-intl";
import Avatar from "../atoms/Avatar";
import {AdminUser} from "../../entities/Admin";

type AdminUserRowProps = {
  user: AdminUser;
  isCurrentUser?: boolean;
  action?: React.ReactNode;
}

const getInitials = (user: AdminUser): string => {
  const initials = `${user.firstName.charAt(0)}${user.lastName.charAt(0)}`.trim();
  return (initials || user.username.charAt(0)).toUpperCase();
}

const AdminUserRow = ({user, isCurrentUser = false, action}: AdminUserRowProps) => {
  const t = useTranslations("common");

  return (
    <li className="flex flex-row flex-wrap sm:flex-nowrap items-start sm:items-center gap-3 py-3">
      <Avatar src={user.avatarUrl} alt={user.username} initials={getInitials(user)}/>
      <div className="flex flex-col flex-1 min-w-0 gap-0.5">
        <span className="flex flex-row flex-wrap items-center gap-x-2 gap-y-1">
          <span className="font-medium break-all">{user.username}</span>
          {user.isAdmin && <span className="badge badge-primary badge-sm">{t("admin")}</span>}
          {isCurrentUser && <span className="badge badge-ghost badge-sm">{t("you")}</span>}
        </span>
        <span className="flex flex-col sm:flex-row sm:gap-1 text-xs text-base-content/60 min-w-0">
          <span className="break-words">{user.firstName} {user.lastName}</span>
          <span className="hidden sm:inline" aria-hidden="true">·</span>
          <span className="break-all sm:truncate">{user.email}</span>
        </span>
      </div>
      {action && <div className="w-full sm:w-auto shrink-0 pl-[3.25rem] sm:pl-0">{action}</div>}
    </li>
  );
}

export default AdminUserRow;
