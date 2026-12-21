'use client';

import React, {useEffect, useState} from "react";
import {useRouter} from "next/navigation";
import {useTranslations} from "next-intl";
import {webPaths} from "../../../../configuration";
import useProfile from "../../../../hooks/useProfile";
import useAdmins from "../../../../hooks/useAdmins";
import {AdminUser} from "../../../../entities/Admin";
import {useToast} from "../../../../contexts/ToastContext";
import {closeModal, openModal} from "../../../../utilities/modalAction";
import {ShieldIcon} from "../../../../components/atoms/Icons";
import PageHeader from "../../../../components/organism/PageHeader";
import ConfirmDialog from "../../../../components/organism/ConfirmDialog";
import AdminStatisticsSection from "./AdminStatisticsSection";
import AdministratorsSection from "./AdministratorsSection";
import AddAdminModal from "./AddAdminModal";

const AddAdminModalId = "add-admin-modal";
const GrantAdminDialogId = "grant-admin-dialog";
const RevokeAdminDialogId = "revoke-admin-dialog";

type AdminPanelProps = {
  currentUsername: string;
}

const AdminPanel = ({currentUsername}: AdminPanelProps) => {
  const t = useTranslations("common");
  const {showToast} = useToast();
  const {admins, adminsAreLoading, grantAdmin, revokeAdmin} = useAdmins();
  const [userToPromote, setUserToPromote] = useState<AdminUser | null>(null);
  const [adminToDemote, setAdminToDemote] = useState<AdminUser | null>(null);

  const isDemotingThemselves = adminToDemote?.username === currentUsername;

  const askToPromote = (user: AdminUser) => {
    closeModal(AddAdminModalId);
    setUserToPromote(user);
    openModal(GrantAdminDialogId);
  };

  const confirmPromotion = async () => {
    if (userToPromote === null) {
      return;
    }
    await grantAdmin(userToPromote.id);
    showToast(t("user_is_now_admin", {username: userToPromote.username}));
  };

  const askToDemote = (admin: AdminUser) => {
    setAdminToDemote(admin);
    openModal(RevokeAdminDialogId);
  };

  const confirmDemotion = async () => {
    if (adminToDemote === null) {
      return;
    }
    await revokeAdmin(adminToDemote.id);
    showToast(t("user_is_no_longer_admin", {username: adminToDemote.username}));
  };

  return (
    <>
      <main className="flex flex-col h-full overflow-hidden bg-base-300">
        <PageHeader title={t("administration")} icon={<ShieldIcon/>}/>
        <div className="h-full overflow-y-auto pb-mobile-nav">
          <div className="flex flex-col gap-6 w-full max-w-4xl mx-auto px-4 py-6">
            <AdminStatisticsSection/>
            <AdministratorsSection
              admins={admins}
              adminsAreLoading={adminsAreLoading}
              currentUsername={currentUsername}
              onAddAdmin={() => openModal(AddAdminModalId)}
              onRemoveAdmin={askToDemote}
            />
          </div>
        </div>
      </main>

      <AddAdminModal id={AddAdminModalId} currentUsername={currentUsername} onSelectUser={askToPromote}/>

      <ConfirmDialog
        id={GrantAdminDialogId}
        title={t("make_admin_title")}
        message={t("make_admin_warning", {username: userToPromote?.username ?? ""})}
        confirmLabel={t("make_admin")}
        errorMessage={t("make_admin_failed")}
        danger={false}
        onConfirm={confirmPromotion}
      />

      <ConfirmDialog
        id={RevokeAdminDialogId}
        title={t("remove_admin_title")}
        message={isDemotingThemselves
          ? t("remove_own_admin_warning")
          : t("remove_admin_warning", {username: adminToDemote?.username ?? ""})}
        confirmLabel={t("remove_admin")}
        errorMessage={t("remove_admin_failed")}
        onConfirm={confirmDemotion}
      />
    </>
  );
};

const AdminPageComponent = () => {
  const router = useRouter();
  const {profile, profileIsLoading} = useProfile();
  const isAdmin = profile?.is_admin === true;

  useEffect(() => {
    if (!profileIsLoading && !isAdmin) {
      router.replace(webPaths.home());
    }
  }, [profileIsLoading, isAdmin, router]);

  if (!isAdmin) {
    return null;
  }

  return <AdminPanel currentUsername={profile.username}/>;
};

export default AdminPageComponent;
