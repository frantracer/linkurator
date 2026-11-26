import React from "react";
import {useTranslations} from "next-intl";
import {AdminUser} from "../../../../entities/Admin";
import Button from "../../../../components/atoms/Button";
import {AddIcon} from "../../../../components/atoms/Icons";
import {Spinner} from "../../../../components/atoms/Spinner";
import AdminUserRow from "../../../../components/molecules/AdminUserRow";

type AdministratorsSectionProps = {
  admins: AdminUser[];
  adminsAreLoading: boolean;
  currentUsername: string;
  onAddAdmin: () => void;
  onRemoveAdmin: (admin: AdminUser) => void;
}

const AdministratorsSection = (
  {admins, adminsAreLoading, currentUsername, onAddAdmin, onRemoveAdmin}: AdministratorsSectionProps
) => {
  const t = useTranslations("common");
  const isLastAdmin = admins.length <= 1;

  return (
    <section className="flex flex-col gap-3" aria-labelledby="admin-administrators-title">
      <h2 id="admin-administrators-title" className="text-base font-semibold">{t("administrators")}</h2>
      <div className="flex flex-col gap-2 px-5 pt-4 pb-2 rounded-2xl border border-neutral bg-base-100">
        <div className="flex flex-row flex-wrap items-center justify-between gap-3">
          <p className="text-sm text-base-content/70">{t("administrators_description")}</p>
          <Button clickAction={onAddAdmin}>
            <AddIcon/>
            {t("make_users_admin")}
          </Button>
        </div>
        {adminsAreLoading
          ? <Spinner/>
          : (
            <ul className="flex flex-col divide-y divide-neutral">
              {admins.map(admin => (
                <AdminUserRow
                  key={admin.id}
                  user={admin}
                  isCurrentUser={admin.username === currentUsername}
                  action={!isLastAdmin &&
                      <Button primary={false} clickAction={() => onRemoveAdmin(admin)}>{t("remove_admin")}</Button>}
                />
              ))}
            </ul>
          )
        }
      </div>
    </section>
  );
}

export default AdministratorsSection;
