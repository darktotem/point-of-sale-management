import {api} from "./client";

export function login( email, password) {
    return api("/api/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
    }  
    )
}


