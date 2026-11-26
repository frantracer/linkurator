import {useMutation, useQuery, useQueryClient} from '@tanstack/react-query';
import {AdminUser} from '../entities/Admin';
import {getAdmins, grantAdmin, revokeAdmin} from '../services/adminService';

type AdminsState = {
  admins: AdminUser[];
  adminsAreLoading: boolean;
  grantAdmin: (userId: string) => Promise<void>;
  revokeAdmin: (userId: string) => Promise<void>;
}

const useAdmins = (): AdminsState => {
  const queryClient = useQueryClient();

  const {data: admins = [], isLoading: adminsAreLoading} = useQuery({
    queryKey: ['admins'],
    queryFn: getAdmins,
    staleTime: 60000,
  });

  const refreshAdminData = () => {
    queryClient.invalidateQueries({queryKey: ['admins']});
    queryClient.invalidateQueries({queryKey: ['adminUserSearch']});
  };

  const grantAdminMutation = useMutation({
    mutationFn: (userId: string) => grantAdmin(userId),
    onSuccess: refreshAdminData,
  });

  const revokeAdminMutation = useMutation({
    mutationFn: (userId: string) => revokeAdmin(userId),
    onSuccess: () => {
      refreshAdminData();
      // Admins can revoke their own privileges, which must take them out of the panel
      queryClient.invalidateQueries({queryKey: ['profile']});
    },
  });

  return {
    admins,
    adminsAreLoading,
    grantAdmin: grantAdminMutation.mutateAsync,
    revokeAdmin: revokeAdminMutation.mutateAsync,
  };
};

export default useAdmins;
