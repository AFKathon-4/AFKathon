export class ApiError extends Error {
  constructor(message: string, readonly status: number) {
    super(message);
  }
}

export async function api<T>(path:string, body?:unknown, method=body===undefined?'GET':'POST'):Promise<T>{
 const response=await fetch(`/api/v1${path}`,{method,headers:{'Content-Type':'application/json'},body:body===undefined?undefined:JSON.stringify(body)});
 if (!response.ok) {
   const payload = await response.json().catch(() => null);
   const message = payload?.error?.message;
   throw new ApiError(typeof message === 'string' && message.trim()
     ? message
     : '요청을 처리하지 못했습니다. 다시 시도해 주세요.', response.status);
 }
 return response.json() as Promise<T>;
}
