import {apiPaths, webPaths, webUrl} from "../configuration";
import axios, {HttpStatusCode} from "axios";
import * as crypto from 'crypto';
import {LoginMethods} from "../entities/LoginMethods";

export type Profile = {
  first_name: string
  last_name: string
  username: string
  avatar_url: string
  email: string
  is_admin: boolean
}

type RegisterResponse = {
  message: string
  confirmation_required: boolean
}

export async function getProfile(): Promise<Profile | null> {
  try {
    const {data, status} = await axios.get<Profile>(apiPaths.profile(), {withCredentials: true});
    if (status === 200) {
      return data
    } else {
      return null;
    }
  } catch (error) {
    return null;
  }
}

const LOGIN_METHODS_TIMEOUT_IN_MS = 3000;
const FALLBACK_LOGIN_METHODS: LoginMethods = {google: false};

export async function getLoginMethods(): Promise<LoginMethods> {
  try {
    const {data} = await axios.get<LoginMethods>(apiPaths.loginMethods(),
      {timeout: LOGIN_METHODS_TIMEOUT_IN_MS});
    return {google: data.google};
  } catch (error) {
    console.error("Unable to get login methods", error);
    return FALLBACK_LOGIN_METHODS;
  }
}

export async function deleteProfile(): Promise<void> {
  const {status} = await axios.delete(apiPaths.profile(), {withCredentials: true});
  if (status !== 204) {
    throw new Error("Error deleting profile");
  }
}

export type PersonalDataChanges = {
  first_name?: string
  last_name?: string
}

export async function updatePersonalData(changes: PersonalDataChanges): Promise<void> {
  const {status} = await axios.patch(apiPaths.profile(), changes, {withCredentials: true});
  if (status !== 204) {
    throw new Error("Error updating personal data");
  }
}

export type UpdateUsernameResult = "updated" | "already_in_use";

export async function updateUsername(username: string): Promise<UpdateUsernameResult> {
  try {
    await axios.patch(apiPaths.profile(), {username: username}, {withCredentials: true});
  } catch (error) {
    if (axios.isAxiosError(error) && error.response?.status === HttpStatusCode.Conflict) {
      return "already_in_use";
    }
    throw error;
  }
  return "updated";
}

function hashPassword(password: string): string {
  const salt = 'linkuratorsalt';
  const saltedPassword = salt + password;
  return crypto.createHash('sha256').update(saltedPassword).digest('hex');
}

export async function login(email: string, password: string): Promise<void> {
  const hashedPassword = hashPassword(password);
  const {status} = await axios.post(apiPaths.loginEmail(), {
    email: email,
    password: hashedPassword
  }, {withCredentials: true});
  if (status !== 200) {
    throw new Error("Error logging in");
  }
}

export async function register(
  firstName: string, lastName: string, username: string, email: string, password: string,
): Promise<boolean> {
  const hashedPassword = hashPassword(password);
  const {status, data} = await axios.post<RegisterResponse>(apiPaths.registerEmail(), {
    email: email,
    password: hashedPassword,
    first_name: firstName,
    last_name: lastName,
    username: username,
    validation_base_url: webUrl(webPaths.registerValidate())
  }, {withCredentials: true});
  if (status !== 201) {
    throw new Error("Error registering");
  }
  return data.confirmation_required;
}

export async function validateNewAccountRequest(requestId: string): Promise<boolean> {
  const {status} = await axios.get(apiPaths.validateEmail(requestId), {withCredentials: true});
  return status === 200;
}

export async function forgotPassword(email: string): Promise<void> {
  const {status} = await axios.post(apiPaths.forgotPassword(),
    {email: email, validate_url: webUrl(webPaths.forgotPassword())});
  if (status !== 204) {
    throw new Error("Error sending forgot password email");
  }
}

export async function changePassword(password: string, requestId: string): Promise<void> {
  const hashedPassword = hashPassword(password);
  const {status} = await axios.post(apiPaths.changePassword(requestId),
    {new_password: hashedPassword});
  if (status !== 204) {
    throw new Error("Error changing password");
  }
}