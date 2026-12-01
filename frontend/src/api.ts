export async function api<T>(path:string, options:RequestInit={}):Promise<T> {
  let response:Response;
  try {
    response=await fetch('/api'+path,{...options,headers:options.body instanceof FormData ? options.headers : {'Content-Type':'application/json',...options.headers}});
  } catch { throw new Error('The backend is unavailable. Start Tiger Construction with start.bat, then retry.'); }
  if(!response.ok){
    const data=await response.json().catch(()=>({detail:`Request failed (${response.status}).`}));
    throw new Error(typeof data.detail==='string'?data.detail:'The request could not be completed.');
  }
  return response.status===204?undefined as T:response.json();
}
export const json = (method:string,data:unknown) => ({method,body:JSON.stringify(data)});
