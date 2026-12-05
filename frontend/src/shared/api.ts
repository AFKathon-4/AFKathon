export async function api<T>(path:string, body?:unknown, method=body===undefined?'GET':'POST'):Promise<T>{
 const response=await fetch(`/api/v1${path}`,{method,headers:{'Content-Type':'application/json'},body:body===undefined?undefined:JSON.stringify(body)});
 if(!response.ok) throw new Error(`API ${response.status}: ${await response.text()}`);
 return response.json() as Promise<T>;
}
