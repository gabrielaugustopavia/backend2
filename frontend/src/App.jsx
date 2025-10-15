import React, {useState} from 'react';
import './styles.css';
import { sendProcess } from './api';

export default function App(){
  const [url, setUrl] = useState('');
  const [status, setStatus] = useState('');
  const [resultUrl, setResultUrl] = useState(null);

  async function handleSubmit(e){
    e.preventDefault();
    setStatus('Processando vídeo...');
    setResultUrl(null);
    try{
      const resp = await sendProcess(url);
      setStatus('Vídeo processado com sucesso!');
      setResultUrl(resp.output_url);
    }catch(err){
      console.error(err);
      setStatus('Erro: ' + (err.message || 'falha'));
    }
  }

  return (
    <div className="container">
      <h1>VideoCutter-AI</h1>
      <form onSubmit={handleSubmit}>
        <input placeholder="Cole o link do YouTube" value={url} onChange={e=>setUrl(e.target.value)}/>
        <button type="submit">Processar</button>
      </form>
      <p>{status}</p>
      {resultUrl && (
        <div className="result">
          <a href={resultUrl} target="_blank" rel="noreferrer">Baixar vídeo cortado</a>
        </div>
      )}
      <footer>Feito com ❤️</footer>
    </div>
  );
}
