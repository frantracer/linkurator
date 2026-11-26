import {useQuery} from '@tanstack/react-query';
import {AdminStatistics} from '../entities/Admin';
import {getAdminStatistics} from '../services/adminService';

type AdminStatisticsState = {
  statistics: AdminStatistics | undefined;
  statisticsAreLoading: boolean;
  statisticsHaveFailed: boolean;
}

const useAdminStatistics = (): AdminStatisticsState => {
  const {data: statistics, isLoading, isError} = useQuery({
    queryKey: ['adminStatistics'],
    queryFn: getAdminStatistics,
    staleTime: 60000,
  });

  return {
    statistics,
    statisticsAreLoading: isLoading,
    statisticsHaveFailed: isError,
  };
};

export default useAdminStatistics;
