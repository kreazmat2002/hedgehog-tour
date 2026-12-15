export interface UserProfile {
  id: string;
  email: string;
  full_name: string;
  default_departure_city: string;
}

export interface AuthResponse {
  token: string;
  user: UserProfile;
}