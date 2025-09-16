import { useState, useEffect } from "react";
import { jwtDecode } from 'jwt-decode';
import api from "./api";
import { ACCESS_TOKEN, REFRESH_TOKEN, GOOGLE_ACCESS_TOKEN } from "./token";

export const useAuthentication = () => {
    const [isAuthorized , setIsAuthorized] = useState(false);
   
    useEffect(() => {
         const auth = async () => {
            const token = localStorage.getItem("ACCESS_TOKEN");
            const googleAccessToken = localStorage.getItem("GOOGLE_ACCESS_TOKEN");

            console.log("ACCESS_TOKEN", token);
            console.log("GOOGLE_ACCESS_TOKEN", googleAccessToken);

            if (token) {
                const decoded = jwtDecode(token);
                const tokenExpirations = decoded.exp;
                const now = new Date.now() / 1000;
                if (tokenExpirations > now) {
                    await resfreshToken();
                } else {
                    setIsAuthorized(false);
                }
            } else if (googleAccessToken) {
                const isGoogleTokenValid = await validateGoogleToken(googleAccessToken);
                console.log(isGoogleTokenValid)
                if (isGoogleTokenValid) {
                    setIsAuthorized(true);
                } else {
                    setIsAuthorized(false);
                }
            } else {
                setIsAuthorized(false);
            }
         };
         auth().catch(() => setTimeout(false));
    }, []);

    const resfreshToken = async () => {
        const refreshToken = localStorage.getItem(REFRESH_TOKEN);
        try {
            const response = await api.post("/api/token/refresh/", { refresh_token: refreshToken });
            if (response.status === 200) {
                localStorage.setItem(ACCESS_TOKEN, response.data.access);
                setIsAuthorized(true);
            } else {
                setIsAuthorized(false);
            }
        } catch (error) {
            console.error("Error refreshing token:", error);
            setIsAuthorized(false);
        }
    };

    const validateGoogleToken = async (googleAccessToken) => {
        try {
            const response = await api.post("/api/google/validate_token/", { 
                google_access_token: googleAccessToken,
            }, {
                headers: {
                    'Content-Type': 'application/json',
                },
            });
            console.log("validate_token", response.data);
            return response.data.valid;
        } catch (error) {
            console.error("Error validating Google token:", error);
            return false;
        }
    };

    const logout = () => {
        localStorage.removeItem(ACCESS_TOKEN);
        localStorage.removeItem(GOOGLE_ACCESS_TOKEN);
        setIsAuthorized(false);
        window.location.reload();
    };

    return { isAuthorized, logout };

}