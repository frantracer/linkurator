import {useQuery} from '@tanstack/react-query';
import {AdminUser} from '../entities/Admin';
import {searchUsers} from '../services/adminService';

type AdminUserSearchState = {
  users: AdminUser[];
  usersAreLoading: boolean;
}

const useAdminUserSearch = (username: string): AdminUserSearchState => {
  const {data: users = [], isLoading: usersAreLoading} = useQuery({
    queryKey: ['adminUserSearch', username],
    queryFn: () => searchUsers(username),
    staleTime: 60000,
    enabled: username.trim() !== "",
  });

  return {
    users,
    usersAreLoading,
  };
};

export default useAdminUserSearch;
