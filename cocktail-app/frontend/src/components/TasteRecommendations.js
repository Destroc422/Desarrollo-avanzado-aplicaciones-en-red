import React, { useId, useState } from 'react';
import { Candy, ChevronRight, Flame, Leaf, Martini } from 'lucide-react';
import { tasteProfiles } from '../features/catalog/tasteProfiles';
import { resolveImageUrl } from '../utils/images';
import './TasteRecommendations.css';

const icons = { sweet: Candy, strong: Flame, smooth: Leaf };

export default function TasteRecommendations({ cocktails, onSelectCocktail, loading, formatPrice }) {
  const [taste, setTaste] = useState(tasteProfiles[0].value);
  const groupId = useId();
  const matches = cocktails.filter((cocktail) => cocktail.taste_profile === taste);
  const status = matches.length === 1 ? '1 trago recomendado' : `${matches.length} tragos recomendados`;

  return (
    <section className="taste-section" id="recomendaciones" aria-labelledby={`${groupId}-title`}>
      <div className="taste-panel">
        <div className="taste-header">
          <div>
            <p className="taste-kicker">Recomendaciones</p>
            <h2 id={`${groupId}-title`}>¿Qué se te antoja?</h2>
          </div>
          <fieldset className="taste-options">
            <legend className="taste-visually-hidden">Elige un perfil de sabor</legend>
            {tasteProfiles.map(({ value, label, hint }) => {
              const Icon = icons[value];
              return (
                <label className="taste-option" data-taste={value} key={value}>
                  <input
                    className="taste-visually-hidden"
                    type="radio"
                    name={groupId}
                    value={value}
                    checked={taste === value}
                    onChange={() => setTaste(value)}
                    aria-labelledby={`${groupId}-${value}-label`}
                    aria-describedby={`${groupId}-${value}-hint`}
                  />
                  <span className="taste-option-content">
                    <span className="taste-option-icon"><Icon size={20} aria-hidden="true" /></span>
                    <span className="taste-option-text">
                      <strong id={`${groupId}-${value}-label`}>{label}</strong>
                      <span className="taste-option-hint" id={`${groupId}-${value}-hint`}>{hint}</span>
                    </span>
                  </span>
                </label>
              );
            })}
          </fieldset>
        </div>

        <p className="taste-status" role="status">
          {loading ? 'Buscando recomendaciones…' : matches.length ? status : 'No hay tragos disponibles para este gusto.'}
        </p>
        {!loading && matches.length > 0 && (
          <ul className="taste-results">
            {matches.map((cocktail) => (
              <li key={cocktail.id}>
                <button className="taste-result" type="button" onClick={() => onSelectCocktail(cocktail)}>
                  <span className="taste-result-thumbnail">
                    {cocktail.image ? <img src={resolveImageUrl(cocktail.image)} alt="" loading="lazy" /> : <Martini size={20} aria-hidden="true" />}
                  </span>
                  <span className="taste-result-text">
                    <strong>{cocktail.name}</strong>
                    {formatPrice && <span>{formatPrice(cocktail.price_cop)}</span>}
                  </span>
                  <ChevronRight size={17} className="taste-result-arrow" aria-hidden="true" />
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  );
}
