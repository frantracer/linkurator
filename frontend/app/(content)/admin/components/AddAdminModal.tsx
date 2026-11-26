import React, {useState} from "react";
import {useTranslations} from "next-intl";
import useAdminUserSearch from "../../../../hooks/useAdminUserSearch";
import {useDebounce} from "../../../../hooks/useDebounce";
import {AdminUser} from "../../../../entities/Admin";
import Button from "../../../../components/atoms/Button";
import InputText from "../../../../components/atoms/InputText";
import Modal from "../../../../components/atoms/Modal";
import {Spinner} from "../../../../components/atoms/Spinner";
import AdminUserRow from "../../../../components/molecules/AdminUserRow";

const UserSearchInputId = "admin-user-search";
const UserSearchHintId = "admin-user-search-hint";

type AddAdminModalProps = {
  id: string;
  currentUsername: string;
  onSelectUser: (user: AdminUser) => void;
}

const AddAdminModal = ({id, currentUsername, onSelectUser}: AddAdminModalProps) => {
  const t = useTranslations("common");
  const [searchText, setSearchText] = useState("");
  const debouncedSearchText = useDebounce(searchText, 300);
  const {users, usersAreLoading} = useAdminUserSearch(debouncedSearchText);

  const hasSearch = debouncedSearchText.trim() !== "";

  return (
    <Modal id={id} title={t("make_users_admin")} size={"md"} onClose={() => setSearchText("")}>
      <div className="flex flex-col gap-4 h-[26rem] max-h-[70dvh]">
        <div className="flex flex-col gap-1.5 shrink-0">
          <label htmlFor={UserSearchInputId} className="text-sm font-medium">{t("username")}</label>
          <InputText
            id={UserSearchInputId}
            placeholder={t("search_users_by_username")}
            describedBy={UserSearchHintId}
            value={searchText}
            onChange={setSearchText}
            autofocus={true}
          />
          <p id={UserSearchHintId} className="text-xs text-base-content/60">{t("make_users_admin_description")}</p>
        </div>
        <div className="flex-1 min-h-0 overflow-y-auto">
          <div role="status" aria-live="polite">
            {hasSearch && usersAreLoading && <Spinner/>}
            {hasSearch && !usersAreLoading && users.length === 0 &&
                <p className="text-sm text-base-content/70">{t("no_users_found")}</p>
            }
          </div>
          {hasSearch && users.length > 0 &&
              <ul className="flex flex-col divide-y divide-neutral">
                {users.map(user => (
                  <AdminUserRow
                    key={user.id}
                    user={user}
                    isCurrentUser={user.username === currentUsername}
                    action={!user.isAdmin &&
                        <Button primary={false} clickAction={() => onSelectUser(user)}>{t("make_admin")}</Button>}
                  />
                ))}
              </ul>
          }
        </div>
      </div>
    </Modal>
  );
}

export default AddAdminModal;
