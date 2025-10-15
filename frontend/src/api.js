export async function sendProcess(videoUrl){
  const res = await fetch('/api/process', {
    method: 'POST',
    headers: {'Content-Type':'application/json'},
    body: JSON.stringify({url: videoUrl})
  });
  if(!res.ok) throw new Error(await res.text());
  return res.json();
}