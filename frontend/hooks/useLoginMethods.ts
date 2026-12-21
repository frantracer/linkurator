import {useQuery} from '@tanstack/react-query';
import {LoginMethods} from '../entities/LoginMethods';
import {getLoginMethods} from '../services/profileService';

const LOGIN_METHODS_STALE_TIME_IN_MS = 5 * 60 * 1000;

type LoginMethodsState = {
  loginMethods: LoginMethods | undefined;
}

const useLoginMethods = (): LoginMethodsState => {
  const {data: loginMethods} = useQuery({
    queryKey: ['loginMethods'],
    queryFn: getLoginMethods,
    staleTime: LOGIN_METHODS_STALE_TIME_IN_MS,
  });

  return {
    loginMethods,
  };
};

export default useLoginMethods;
