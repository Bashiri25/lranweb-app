export type PublicId=string&{readonly __brand:"PublicId"};
export type ISODateTime=string&{readonly __brand:"ISODateTime"};
export interface ApiError{code:string;message:string;details?:Record<string,unknown>;requestId?:string}
export interface PaginatedResponse<T>{count:number;next:string|null;previous:string|null;results:T[]}
export interface CurrentUser{id:PublicId;displayName:string;avatarUrl?:string|null}
