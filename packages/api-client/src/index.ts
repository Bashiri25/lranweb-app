import type {ApiError} from "@lran/shared-types";
export interface ApiClientConfig{baseUrl:string;getAccessToken?:()=>Promise<string|null>}
export class ApiRequestError extends Error{constructor(public readonly status:number,public readonly payload:ApiError|null){super(payload?.message??"ارتباط با سرور با مشکل روبه‌رو شد.");this.name="ApiRequestError"}}
export function createApiClient(config:ApiClientConfig){
 async function request<T>(path:string,init:RequestInit={}):Promise<T>{
  const token=await config.getAccessToken?.();const headers=new Headers(init.headers);headers.set("Accept","application/json");
  if(init.body&&!headers.has("Content-Type"))headers.set("Content-Type","application/json");if(token)headers.set("Authorization",`Bearer ${token}`);
  const response=await fetch(new URL(path,config.baseUrl),{...init,headers,credentials:"include"});
  if(!response.ok){let payload:ApiError|null=null;try{payload=await response.json() as ApiError}catch{/* پاسخ ممکن است JSON نباشد */}throw new ApiRequestError(response.status,payload)}
  if(response.status===204)return undefined as T;return response.json() as Promise<T>;
 }
 return {get:<T>(path:string)=>request<T>(path),post:<T>(path:string,body:unknown)=>request<T>(path,{method:"POST",body:JSON.stringify(body)}),patch:<T>(path:string,body:unknown)=>request<T>(path,{method:"PATCH",body:JSON.stringify(body)}),delete:<T>(path:string)=>request<T>(path,{method:"DELETE"})};
}
