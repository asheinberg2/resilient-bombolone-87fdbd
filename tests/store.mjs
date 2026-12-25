// In-memory adapter for the conditional writes used by Netlify Blobs.
export function memoryStore(){
 let data, version=0
 return {
  async getWithMetadata(){return data?{data:structuredClone(data),etag:String(version)}:null},
  async setJSON(key,value,options){
    if(data ? options.onlyIfMatch!==String(version) : !options.onlyIfNew) return {modified:false}
    data=structuredClone(value)
    version++
    return {modified:true}
  }
 }
}
