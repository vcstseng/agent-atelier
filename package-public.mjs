import {mkdir,copyFile,readdir,readFile,writeFile} from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
const root=path.dirname(fileURLToPath(import.meta.url));
export const files=['index.html','styles.css','app.mjs','composer.mjs','assets/nadia.webp','data/library.json','data/provenance.json','data/marie-curie-reference.md'];
export async function packagePublic(dest=path.join(root,'dist')){await mkdir(dest,{recursive:false});const proof={scope:'static-public-only; no runtime, private state or conversations',files:{}};for(const rel of files){const out=path.join(dest,rel);await mkdir(path.dirname(out),{recursive:true});await copyFile(path.join(root,rel),out);proof.files[rel]=createHash('sha256').update(await readFile(out)).digest('hex');}await writeFile(path.join(dest,'.nojekyll'),'');return proof;}
if(process.argv[1]&&path.resolve(process.argv[1])===fileURLToPath(import.meta.url)){const proof=await packagePublic();console.log(JSON.stringify({status:'packaged',fileCount:files.length,scope:proof.scope}));}
